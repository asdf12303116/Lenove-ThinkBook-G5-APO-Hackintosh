// 为 macOS 暴露传统 Processor 对象，并映射到本机 DSDT 的 ACPI0007 处理器设备。
// 本机 DSDT：\_SB.PLTF.C000 .. C00F（16 个逻辑处理器），没有 Processor() 对象。
DefinitionBlock ("", "SSDT", 2, "HACK", "CPUR", 0x00000001)
{
    External (_SB_.PLTF.C000, DeviceObj)
    External (_SB_.PLTF.C001, DeviceObj)
    External (_SB_.PLTF.C002, DeviceObj)
    External (_SB_.PLTF.C003, DeviceObj)
    External (_SB_.PLTF.C004, DeviceObj)
    External (_SB_.PLTF.C005, DeviceObj)
    External (_SB_.PLTF.C006, DeviceObj)
    External (_SB_.PLTF.C007, DeviceObj)
    External (_SB_.PLTF.C008, DeviceObj)
    External (_SB_.PLTF.C009, DeviceObj)
    External (_SB_.PLTF.C00A, DeviceObj)
    External (_SB_.PLTF.C00B, DeviceObj)
    External (_SB_.PLTF.C00C, DeviceObj)
    External (_SB_.PLTF.C00D, DeviceObj)
    External (_SB_.PLTF.C00E, DeviceObj)
    External (_SB_.PLTF.C00F, DeviceObj)

    Scope (\_SB)
    {
        Processor (PR00, 0x00, 0x00000810, 0x06) { Return (\_SB.PLTF.C000) }
        Processor (PR01, 0x01, 0x00000810, 0x06) { Return (\_SB.PLTF.C001) }
        Processor (PR02, 0x02, 0x00000810, 0x06) { Return (\_SB.PLTF.C002) }
        Processor (PR03, 0x03, 0x00000810, 0x06) { Return (\_SB.PLTF.C003) }
        Processor (PR04, 0x04, 0x00000810, 0x06) { Return (\_SB.PLTF.C004) }
        Processor (PR05, 0x05, 0x00000810, 0x06) { Return (\_SB.PLTF.C005) }
        Processor (PR06, 0x06, 0x00000810, 0x06) { Return (\_SB.PLTF.C006) }
        Processor (PR07, 0x07, 0x00000810, 0x06) { Return (\_SB.PLTF.C007) }
        Processor (PR08, 0x08, 0x00000810, 0x06) { Return (\_SB.PLTF.C008) }
        Processor (PR09, 0x09, 0x00000810, 0x06) { Return (\_SB.PLTF.C009) }
        Processor (PR10, 0x0A, 0x00000810, 0x06) { Return (\_SB.PLTF.C00A) }
        Processor (PR11, 0x0B, 0x00000810, 0x06) { Return (\_SB.PLTF.C00B) }
        Processor (PR12, 0x0C, 0x00000810, 0x06) { Return (\_SB.PLTF.C00C) }
        Processor (PR13, 0x0D, 0x00000810, 0x06) { Return (\_SB.PLTF.C00D) }
        Processor (PR14, 0x0E, 0x00000810, 0x06) { Return (\_SB.PLTF.C00E) }
        Processor (PR15, 0x0F, 0x00000810, 0x06) { Return (\_SB.PLTF.C00F) }
    }
}
