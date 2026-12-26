// Minimal local phx-vcnstage replacement using PhxBringup selector 125 (VCN_STAGE_FW).
// Stages the VCN 4.0.2 firmware payload into the kernel staging buffer and asks the PSP to load it.
#include <IOKit/IOKitLib.h>
#include <CoreFoundation/CoreFoundation.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <vector>
#include <string>

#include "rdna3_vcn_firmware.h"

static constexpr uint32_t kUcType = 0x4E34384Eu; // "N48N"
static constexpr uint32_t kSelHello = 0;
static constexpr uint32_t kSelVcnStageFw = 125;
static constexpr uint32_t kFwTypeVcn = 13;
static constexpr uint32_t kChunk = 4096;

static bool read_file(const char *path, std::vector<uint8_t> &out) {
    FILE *f = std::fopen(path, "rb");
    if (!f) return false;
    std::fseek(f, 0, SEEK_END);
    long n = std::ftell(f);
    std::fseek(f, 0, SEEK_SET);
    if (n <= 0) { std::fclose(f); return false; }
    out.resize(static_cast<size_t>(n));
    bool ok = std::fread(out.data(), 1, out.size(), f) == out.size();
    std::fclose(f);
    return ok;
}

int main(int argc, char **argv) {
    if (argc != 3 || std::strcmp(argv[1], "stage") != 0) {
        std::fprintf(stderr, "usage: %s stage <vcn_4_0_2.bin>\n", argv[0]);
        return 2;
    }
    const char *path = argv[2];
    const char *base = std::strrchr(path, '/');
    base = base ? base + 1 : path;

    std::vector<uint8_t> data;
    if (!read_file(path, data)) {
        std::fprintf(stderr, "phx-vcnstage: cannot read %s\n", path);
        return 1;
    }
    const rdna3::VcnFirmwareProfile profile{{4, 0, 2}, "vcn_4_0_2.bin"};
    rdna3::VcnFirmwareImage image{};
    if (!rdna3::vcn_firmware_image_parse(base, data.data(), data.size(), profile, image)) {
        std::fprintf(stderr, "phx-vcnstage: %s is not a valid vcn_4_0_2.bin\n", path);
        return 1;
    }
    if (image.payload_size == 0 || image.payload_offset + image.payload_size > data.size()) {
        std::fprintf(stderr, "phx-vcnstage: invalid payload range\n");
        return 1;
    }

    io_service_t svc = IOServiceGetMatchingService(kIOMainPortDefault, IOServiceMatching("PhxBringup"));
    if (svc == IO_OBJECT_NULL) {
        std::fprintf(stderr, "phx-vcnstage: PhxBringup service not found\n");
        return 1;
    }
    io_connect_t conn = IO_OBJECT_NULL;
    kern_return_t kr = IOServiceOpen(svc, mach_task_self(), kUcType, &conn);
    IOObjectRelease(svc);
    if (kr != kIOReturnSuccess) {
        std::fprintf(stderr, "phx-vcnstage: IOServiceOpen: 0x%08x\n", kr);
        return 1;
    }

    uint64_t helloIn[2] = {1u, 0u};
    uint64_t helloOut[4] = {0, 0, 0, 0};
    uint32_t helloCount = 4u;
    kr = IOConnectCallScalarMethod(conn, kSelHello, helloIn, 2, helloOut, &helloCount);
    if (kr != kIOReturnSuccess) {
        std::fprintf(stderr, "phx-vcnstage: HELLO: 0x%08x\n", kr);
        IOServiceClose(conn);
        return 1;
    }

    const uint8_t *payload = data.data() + image.payload_offset;
    uint32_t staged = 0;
    while (staged < image.payload_size) {
        const uint32_t n = (image.payload_size - staged > kChunk) ? kChunk : (image.payload_size - staged);
        uint64_t in[3] = {1u, staged, n};
        uint64_t out[4] = {0, 0, 0, 0};
        uint32_t outCount = 4u;
        kr = IOConnectCallMethod(conn, kSelVcnStageFw, in, 3, payload + staged, n,
                                 out, &outCount, NULL, NULL);
        if (kr != kIOReturnSuccess) {
            std::fprintf(stderr, "phx-vcnstage: stage chunk at 0x%x: 0x%08x\n", staged, kr);
            IOServiceClose(conn);
            return 1;
        }
        staged += n;
    }

    uint64_t loadIn[3] = {2u, 0u, staged};
    uint64_t loadOut[4] = {0, 0, 0, 0};
    uint32_t loadCount = 4u;
    kr = IOConnectCallScalarMethod(conn, kSelVcnStageFw, loadIn, 3, loadOut, &loadCount);
    if (kr != kIOReturnSuccess) {
        std::fprintf(stderr, "phx-vcnstage: LOAD_IP_FW: 0x%08x\n", kr);
        IOServiceClose(conn);
        return 1;
    }
    const uint32_t status = static_cast<uint32_t>(loadOut[0]);
    const uint64_t fwAddr = (loadOut[3] << 32) | loadOut[2];
    std::printf("phx-vcnstage: staged %u bytes, status=0x%08x fw_addr=0x%llx\n",
                staged, status, static_cast<unsigned long long>(fwAddr));
    if (status != 0 || fwAddr == 0) {
        IOServiceClose(conn);
        return 1;
    }

    uint64_t latchIn[3] = {3u, 0u, 0u};
    uint64_t latchOut[4] = {0, 0, 0, 0};
    uint32_t latchCount = 4u;
    kr = IOConnectCallScalarMethod(conn, kSelVcnStageFw, latchIn, 3, latchOut, &latchCount);
    if (kr == kIOReturnSuccess) {
        std::printf("phx-vcnstage: firmware_loaded=%llu fw_mc=0x%llx fw_bytes=%llu\n",
                    static_cast<unsigned long long>(latchOut[0]),
                    static_cast<unsigned long long>(latchOut[1]),
                    static_cast<unsigned long long>(latchOut[2]));
    }
    IOServiceClose(conn);
    return 0;
}
