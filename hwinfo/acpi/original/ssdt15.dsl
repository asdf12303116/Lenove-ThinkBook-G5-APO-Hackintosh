/*
 * Intel ACPI Component Architecture
 * AML/ASL+ Disassembler version 20250404 (64-bit version)
 * Copyright (c) 2000 - 2025 Intel Corporation
 * 
 * Disassembling to symbolic ASL+ operators
 *
 * Disassembly of ssdt15.dat
 *
 * Original Table Header:
 *     Signature        "SSDT"
 *     Length           0x00001044 (4164)
 *     Revision         0x02
 *     Checksum         0x6C
 *     OEM ID           "LENOVO"
 *     OEM Table ID     "CB-01   "
 *     OEM Revision     0x00000001 (1)
 *     Compiler ID      "ACPI"
 *     Compiler Version 0x00040000 (262144)
 */
DefinitionBlock ("", "SSDT", 2, "LENOVO", "CB-01   ", 0x00000001)
{
    External (_SB_.ALIB, MethodObj)    // 2 Arguments
    External (_SB_.PCI0.GPP1, DeviceObj)
    External (_SB_.PCI0.GPP2, DeviceObj)
    External (_SB_.PCI0.GPP2.WWAN, DeviceObj)
    External (_SB_.PCI0.GPP5, DeviceObj)
    External (_SB_.PCI0.GPP5.RTL8, DeviceObj)
    External (_SB_.PCI0.GPP6, DeviceObj)
    External (_SB_.PCI0.GPP6.WLAN, DeviceObj)
    External (_SB_.PCI0.GPP6.WLAN.FMNM, IntObj)
    External (_SB_.PCI0.GPP6.WLAN.WFTY, IntObj)
    External (_SB_.PCI0.GPP7, DeviceObj)
    External (_SB_.PCI0.GPP7._ADR, IntObj)
    External (_SB_.PCI0.GPP7.DEV0, DeviceObj)
    External (M017, MethodObj)    // 6 Arguments
    External (M019, MethodObj)    // 4 Arguments
    External (M020, MethodObj)    // 5 Arguments
    External (M037, DeviceObj)
    External (M046, IntObj)
    External (M047, IntObj)
    External (M050, DeviceObj)
    External (M051, DeviceObj)
    External (M052, DeviceObj)
    External (M053, DeviceObj)
    External (M054, DeviceObj)
    External (M055, DeviceObj)
    External (M056, DeviceObj)
    External (M057, DeviceObj)
    External (M058, DeviceObj)
    External (M059, DeviceObj)
    External (M062, DeviceObj)
    External (M068, DeviceObj)
    External (M069, DeviceObj)
    External (M070, DeviceObj)
    External (M071, DeviceObj)
    External (M072, DeviceObj)
    External (M074, DeviceObj)
    External (M075, DeviceObj)
    External (M076, DeviceObj)
    External (M077, DeviceObj)
    External (M078, DeviceObj)
    External (M079, DeviceObj)
    External (M080, DeviceObj)
    External (M081, DeviceObj)
    External (M082, FieldUnitObj)
    External (M083, FieldUnitObj)
    External (M084, FieldUnitObj)
    External (M085, FieldUnitObj)
    External (M086, FieldUnitObj)
    External (M087, FieldUnitObj)
    External (M088, FieldUnitObj)
    External (M089, FieldUnitObj)
    External (M090, FieldUnitObj)
    External (M091, FieldUnitObj)
    External (M092, FieldUnitObj)
    External (M093, FieldUnitObj)
    External (M094, FieldUnitObj)
    External (M095, FieldUnitObj)
    External (M096, FieldUnitObj)
    External (M097, FieldUnitObj)
    External (M098, FieldUnitObj)
    External (M099, FieldUnitObj)
    External (M100, FieldUnitObj)
    External (M101, FieldUnitObj)
    External (M102, FieldUnitObj)
    External (M103, FieldUnitObj)
    External (M104, FieldUnitObj)
    External (M105, FieldUnitObj)
    External (M106, FieldUnitObj)
    External (M107, FieldUnitObj)
    External (M108, FieldUnitObj)
    External (M109, FieldUnitObj)
    External (M110, FieldUnitObj)
    External (M115, BuffObj)
    External (M116, BuffFieldObj)
    External (M117, BuffFieldObj)
    External (M118, BuffFieldObj)
    External (M119, BuffFieldObj)
    External (M120, BuffFieldObj)
    External (M122, FieldUnitObj)
    External (M127, DeviceObj)
    External (M128, FieldUnitObj)
    External (M131, FieldUnitObj)
    External (M132, FieldUnitObj)
    External (M133, FieldUnitObj)
    External (M134, FieldUnitObj)
    External (M135, FieldUnitObj)
    External (M136, FieldUnitObj)
    External (M220, FieldUnitObj)
    External (M221, FieldUnitObj)
    External (M226, FieldUnitObj)
    External (M227, DeviceObj)
    External (M229, FieldUnitObj)
    External (M231, FieldUnitObj)
    External (M233, FieldUnitObj)
    External (M235, FieldUnitObj)
    External (M23A, FieldUnitObj)
    External (M251, FieldUnitObj)
    External (M280, FieldUnitObj)
    External (M290, FieldUnitObj)
    External (M29A, FieldUnitObj)
    External (M310, FieldUnitObj)
    External (M31C, FieldUnitObj)
    External (M320, FieldUnitObj)
    External (M321, FieldUnitObj)
    External (M322, FieldUnitObj)
    External (M323, FieldUnitObj)
    External (M324, FieldUnitObj)
    External (M325, FieldUnitObj)
    External (M326, FieldUnitObj)
    External (M327, FieldUnitObj)
    External (M328, FieldUnitObj)
    External (M329, DeviceObj)
    External (M32A, DeviceObj)
    External (M32B, DeviceObj)
    External (M330, DeviceObj)
    External (M331, FieldUnitObj)
    External (M378, FieldUnitObj)
    External (M379, FieldUnitObj)
    External (M380, FieldUnitObj)
    External (M381, FieldUnitObj)
    External (M382, FieldUnitObj)
    External (M383, FieldUnitObj)
    External (M384, FieldUnitObj)
    External (M385, FieldUnitObj)
    External (M386, FieldUnitObj)
    External (M387, FieldUnitObj)
    External (M388, FieldUnitObj)
    External (M389, FieldUnitObj)
    External (M390, FieldUnitObj)
    External (M391, FieldUnitObj)
    External (M392, FieldUnitObj)
    External (M404, BuffObj)
    External (M408, MutexObj)
    External (M414, FieldUnitObj)
    External (M444, FieldUnitObj)
    External (M449, FieldUnitObj)
    External (M453, FieldUnitObj)
    External (M454, FieldUnitObj)
    External (M455, FieldUnitObj)
    External (M456, FieldUnitObj)
    External (M457, FieldUnitObj)
    External (M460, MethodObj)    // 7 Arguments
    External (M4C0, FieldUnitObj)
    External (M4F0, FieldUnitObj)
    External (M610, FieldUnitObj)
    External (M620, FieldUnitObj)
    External (M631, FieldUnitObj)
    External (M652, FieldUnitObj)

    Scope (\_SB.PCI0.GPP1)
    {
        Method (_PRW, 0, NotSerialized)  // _PRW: Power Resources for Wake
        {
            M460 ("PLA-ASL-\\_SB.PCI0.GPP1._PRW Return GPRW (0x8, 0x4)\n", Zero, Zero, Zero, Zero, Zero, Zero)
            Return (Package (0x02)
            {
                0x08, 
                0x04
            })
        }
    }

    Scope (\_SB.PCI0.GPP2)
    {
        Method (_PRW, 0, NotSerialized)  // _PRW: Power Resources for Wake
        {
            M460 ("PLA-ASL-\\_SB.PCI0.GPP2._PRW Return GPRW (0x8, 0x4)\n", Zero, Zero, Zero, Zero, Zero, Zero)
            Return (Package (0x02)
            {
                0x08, 
                0x04
            })
        }
    }

    Scope (\_SB.PCI0.GPP2.WWAN)
    {
        Name (_S0W, 0x04)  // _S0W: S0 Device Wake State
    }

    Scope (\_SB.PCI0.GPP5)
    {
        Name (_S0W, 0x04)  // _S0W: S0 Device Wake State
        Name (EWPM, 0x01)
        Method (_PRW, 0, NotSerialized)  // _PRW: Power Resources for Wake
        {
            If ((EWPM == One))
            {
                M460 ("PLA-ASL-\\_SB.PCI0.GPP5._PRW Return GPRW (0xF, 0x4)\n", Zero, Zero, Zero, Zero, Zero, Zero)
                Return (Package (0x02)
                {
                    0x0F, 
                    0x04
                })
            }
            Else
            {
                M460 ("PLA-ASL-\\_SB.PCI0.GPP5._PRW Return GPRW (0xF, 0x0)\n", Zero, Zero, Zero, Zero, Zero, Zero)
                Return (Package (0x02)
                {
                    0x0F, 
                    Zero
                })
            }
        }
    }

    Scope (\_SB.PCI0.GPP5.RTL8)
    {
        Name (_S0W, 0x04)  // _S0W: S0 Device Wake State
    }

    Scope (\_SB.PCI0.GPP6)
    {
        Name (_S0W, Zero)  // _S0W: S0 Device Wake State
        Method (_PRW, 0, NotSerialized)  // _PRW: Power Resources for Wake
        {
            M460 ("PLA-ASL-\\_SB.PCI0.GPP6._PRW Return GPRW (0xE, 0x4)\n", Zero, Zero, Zero, Zero, Zero, Zero)
            Return (Package (0x02)
            {
                0x0E, 
                0x04
            })
        }

        Method (QDSW, 3, NotSerialized)
        {
            M460 ("PLA-ASL-\\_SB.PCI0.GPP6._DSW\n", Zero, Zero, Zero, Zero, Zero, Zero)
        }

        Method (RTKW, 0, Serialized)
        {
            \_SB.ALIB (0x13, 0x12)
            Sleep (0x05)
            Local1 = Zero
            Local2 = 0x2775
            While ((((Local1 & 0x28) != 0x20) && (Local2 > Zero)))
            {
                Local1 = M017 (Zero, 0x02, 0x02, 0x6B, Zero, 0x08)
                Local2 = (Local2 - One)
                Stall (0x63)
            }

            Sleep (0x64)
        }
    }

    Scope (\_SB.PCI0.GPP6.WLAN)
    {
        OperationRegion (PCIC, PCI_Config, Zero, 0x04)
        Field (PCIC, WordAcc, NoLock, Preserve)
        {
            DVID,   16, 
            DDID,   16
        }

        Name (MTDX, Package (0x1F)
        {
            0x4D, 
            0x54, 
            0x44, 
            0x53, 
            One, 
            Zero, 
            0x02, 
            One, 
            0x1E, 
            0x1C, 
            0x1C, 
            0x1C, 
            0x1C, 
            0x1B, 
            0x1B, 
            0x1B, 
            0x1B, 
            0x1B, 
            0x1B, 
            0x02, 
            0x1E, 
            0x1C, 
            0x1C, 
            0x1C, 
            0x1C, 
            0x1B, 
            0x1B, 
            0x1B, 
            0x1B, 
            0x1B, 
            0x1B
        })
        Name (MTDY, Package (0x1F)
        {
            0x4D, 
            0x54, 
            0x44, 
            0x53, 
            One, 
            Zero, 
            0x02, 
            One, 
            0x20, 
            0x21, 
            0x21, 
            0x21, 
            0x21, 
            Zero, 
            Zero, 
            Zero, 
            Zero, 
            Zero, 
            Zero, 
            0x02, 
            0x20, 
            0x21, 
            0x21, 
            0x21, 
            0x21, 
            Zero, 
            Zero, 
            Zero, 
            Zero, 
            Zero, 
            Zero
        })
        Name (MTDZ, Package (0x1F)
        {
            0x4D, 
            0x54, 
            0x44, 
            0x53, 
            One, 
            Zero, 
            0x02, 
            One, 
            0x1E, 
            0x1C, 
            0x1C, 
            0x1C, 
            0x1C, 
            Zero, 
            Zero, 
            Zero, 
            Zero, 
            Zero, 
            Zero, 
            0x02, 
            0x1E, 
            0x1C, 
            0x1C, 
            0x1C, 
            0x1C, 
            Zero, 
            Zero, 
            Zero, 
            Zero, 
            Zero, 
            Zero
        })
        Name (MTCX, Package (0x0C)
        {
            0x4D, 
            0x54, 
            0x43, 
            0x4C, 
            One, 
            One, 
            Zero, 
            0xC4, 
            Zero, 
            0x18, 
            Zero, 
            Zero
        })
        Name (MTCY, Package (0x0C)
        {
            0x4D, 
            0x54, 
            0x43, 
            0x4C, 
            One, 
            Zero, 
            Zero, 
            Zero, 
            Zero, 
            Zero, 
            Zero, 
            Zero
        })
        Method (MTCL, 0, Serialized)
        {
            If (((WFTY == One) && (FMNM == Zero)))
            {
                Return (MTCY) /* \_SB_.PCI0.GPP6.WLAN.MTCY */
            }
            Else
            {
                Return (MTCY) /* \_SB_.PCI0.GPP6.WLAN.MTCY */
            }
        }

        Method (MTDS, 0, Serialized)
        {
            If ((FMNM == Zero))
            {
                If ((WFTY == One))
                {
                    Return (MTDY) /* \_SB_.PCI0.GPP6.WLAN.MTDY */
                }
                Else
                {
                    Return (MTDY) /* \_SB_.PCI0.GPP6.WLAN.MTDY */
                }
            }
            Else
            {
                Return (MTDY) /* \_SB_.PCI0.GPP6.WLAN.MTDY */
            }
        }

        Method (RWRD, 0, Serialized)
        {
            Name (RWR1, Package (0x18)
            {
                0x52, 
                0x54, 
                One, 
                One, 
                0x80, 
                0x80, 
                0x80, 
                0x80, 
                0x80, 
                0x80, 
                0x80, 
                0x80, 
                0x80, 
                0x80, 
                0x80, 
                0x80, 
                0x80, 
                0x80, 
                0x80, 
                0x80, 
                0x80, 
                0x80, 
                0x80, 
                0x80
            })
            Name (RWR2, Package (0x18)
            {
                0x52, 
                0x54, 
                One, 
                One, 
                0x80, 
                0x84, 
                0x84, 
                0x84, 
                0x84, 
                0x80, 
                0x84, 
                0x84, 
                0x84, 
                0x84, 
                0x80, 
                0x84, 
                0x84, 
                0x84, 
                0x84, 
                0x80, 
                0x84, 
                0x84, 
                0x84, 
                0x84
            })
            Name (RWR3, Package (0x30)
            {
                0x52, 
                0x54, 
                0x02, 
                One, 
                0x80, 
                0x80, 
                0x80, 
                0x80, 
                0x80, 
                0x6C, 
                0x6C, 
                0x6C, 
                0x6C, 
                0x6C, 
                0x6C, 
                0x80, 
                0x80, 
                0x80, 
                0x80, 
                0x80, 
                0x6C, 
                0x6C, 
                0x6C, 
                0x6C, 
                0x6C, 
                0x6C, 
                0x80, 
                0x80, 
                0x80, 
                0x80, 
                0x80, 
                0x6C, 
                0x6C, 
                0x6C, 
                0x6C, 
                0x6C, 
                0x6C, 
                0x80, 
                0x80, 
                0x80, 
                0x80, 
                0x80, 
                0x6C, 
                0x6C, 
                0x6C, 
                0x6C, 
                0x6C, 
                0x6C
            })
            If ((FMNM == One))
            {
                Return (RWR2) /* \_SB_.PCI0.GPP6.WLAN.RWRD.RWR2 */
            }
            ElseIf ((WFTY == 0x02))
            {
                Return (RWR2) /* \_SB_.PCI0.GPP6.WLAN.RWRD.RWR2 */
            }
            Else
            {
                Return (RWR2) /* \_SB_.PCI0.GPP6.WLAN.RWRD.RWR2 */
            }
        }

        Method (RWSI, 0, Serialized)
        {
            Name (RWS1, Package (0x01)
            {
                One
            })
            Return (RWS1) /* \_SB_.PCI0.GPP6.WLAN.RWSI.RWS1 */
        }

        Method (_S0W, 0, NotSerialized)  // _S0W: S0 Device Wake State
        {
            M460 ("PLA-ASL-\\_SB.PCI0.GPP6.WLAN._S0W - DID:%x VID:%x\n", DVID, DDID, Zero, Zero, Zero, Zero)
            If (((DVID == 0x17CB) && (DDID == 0x1103)))
            {
                M460 ("PLA-ASL-\\_SB.PCI0.GPP6.WLAN._S0W : 3\n", Zero, Zero, Zero, Zero, Zero, Zero)
                Return (0x03)
            }
            Else
            {
                M460 ("PLA-ASL-\\_SB.PCI0.GPP6.WLAN._S0W : 4\n", Zero, Zero, Zero, Zero, Zero, Zero)
                Return (0x04)
            }
        }

        Method (QDSW, 3, NotSerialized)
        {
            M460 ("PLA-ASL-\\_SB.PCI0.GPP6.WLAN._DSW\n", Zero, Zero, Zero, Zero, Zero, Zero)
        }

        OperationRegion (WLPC, PCI_Config, Zero, 0x90)
        Field (WLPC, ByteAcc, NoLock, Preserve)
        {
            WVID,   16, 
            Offset (0x44), 
            ICAP,   32, 
            ICTR,   16, 
            Offset (0x84), 
            MCAP,   32, 
            MCTR,   16
        }

        PowerResource (WRST, 0x05, 0x0000)
        {
            Method (_STA, 0, NotSerialized)  // _STA: Status
            {
                Return (One)
            }

            Method (_ON, 0, NotSerialized)  // _ON_: Power On
            {
            }

            Method (_OFF, 0, NotSerialized)  // _OFF: Power Off
            {
            }

            Method (_RST, 0, NotSerialized)  // _RST: Device Reset
            {
                If ((WVID == 0x14C3))
                {
                    If ((MCAP & 0x10000000))
                    {
                        Local0 = MCTR /* \_SB_.PCI0.GPP6.WLAN.MCTR */
                        Local0 |= 0x8000
                        MCTR = Local0
                    }
                }
                ElseIf ((ICAP & 0x10000000))
                {
                    Local0 = ICTR /* \_SB_.PCI0.GPP6.WLAN.ICTR */
                    Local0 |= 0x8000
                    ICTR = Local0
                }
            }
        }

        Method (_PRR, 0, NotSerialized)  // _PRR: Power Resource for Reset
        {
            Return (Package (0x01)
            {
                WRST
            })
        }
    }

    Scope (\_SB.PCI0.GPP7)
    {
        Method (_PRW, 0, NotSerialized)  // _PRW: Power Resources for Wake
        {
            M460 ("PLA-ASL-\\_SB.PCI0.GPP7._PRW Return GPRW (0x2, 0x4)\n", Zero, Zero, Zero, Zero, Zero, Zero)
            Return (Package (0x02)
            {
                0x02, 
                0x04
            })
        }

        Method (_DSD, 0, Serialized)  // _DSD: Device-Specific Data
        {
            M460 ("PLA-ASL-\\_SB.PCI0.GPP7._DSD\n", Zero, Zero, Zero, Zero, Zero, Zero)
            Return (Package (0x04)
            {
                ToUUID ("efcc06cc-73ac-4bc3-bff0-76143807c389") /* Unknown UUID */, 
                Package (0x02)
                {
                    Package (0x02)
                    {
                        "ExternalFacingPort", 
                        One
                    }, 

                    Package (0x02)
                    {
                        "UID", 
                        Zero
                    }
                }, 

                ToUUID ("6211e2c0-58a3-4af3-90e1-927a4e0c55a4") /* Unknown UUID */, 
                Package (0x01)
                {
                    Package (0x02)
                    {
                        "HotPlugSupportInD3", 
                        One
                    }
                }
            })
        }
    }

    Scope (\_SB.PCI0.GPP7.DEV0)
    {
        Name (_S0W, 0x04)  // _S0W: S0 Device Wake State
        Name (RPB, Zero)
        Name (RPD, Zero)
        Name (RPF, Zero)
        Method (_RMV, 0, Serialized)  // _RMV: Removal Status
        {
            M460 ("PLA-ASL-\\_SB.PCI0.GPP7.DEV0 _RMV\n", Zero, Zero, Zero, Zero, Zero, Zero)
            Return (One)
        }

        Method (_INI, 0, Serialized)  // _INI: Initialize
        {
            M460 ("PLA-ASL-\\_SB.PCI0.GPP7.DEV0._INI\n", Zero, Zero, Zero, Zero, Zero, Zero)
            RPD = (\_SB.PCI0.GPP7._ADR >> 0x10)
            RPF = (\_SB.PCI0.GPP7._ADR & 0xFFFF)
        }

        Method (SD7E, 0, Serialized)
        {
            M460 ("PLA-ASL-\\_SB.PCI0.GPP7.DEV0.SD7E\n", Zero, Zero, Zero, Zero, Zero, Zero)
            Local0 = M017 (RPB, RPD, RPF, 0x19, Zero, 0x08)
            If ((M017 (Local0, Zero, Zero, 0x08, 0x08, 0x18) == 0x00010802))
            {
                Local0 = M019 (RPB, RPD, RPF, 0x60)
                M020 (RPB, RPD, RPF, 0x60, Local0)
                Local0 = M019 (RPB, RPD, RPF, 0x0160)
                M020 (RPB, RPD, RPF, 0x0160, Local0)
            }
        }

        Method (_PS0, 0, NotSerialized)  // _PS0: Power State 0
        {
            M460 ("PLA-ASL-\\_SB.PCI0.GPP7.DEV0._PS0\n", Zero, Zero, Zero, Zero, Zero, Zero)
            SD7E ()
        }

        Method (_PS3, 0, NotSerialized)  // _PS3: Power State 3
        {
            M460 ("PLA-ASL-\\_SB.PCI0.GPP7.DEV0._PS3\n", Zero, Zero, Zero, Zero, Zero, Zero)
        }

        Method (_DSD, 0, Serialized)  // _DSD: Device-Specific Data
        {
            M460 ("PLA-ASL-\\_SB.PCI0.GPP7.DEV0._DSD\n", Zero, Zero, Zero, Zero, Zero, Zero)
            Name (PDSD, Package (0x02)
            {
                ToUUID ("5025030f-842f-4ab4-a561-99a5189762d0") /* Unknown UUID */, 
                Package (0x01)
                {
                    Package (0x02)
                    {
                        "StorageD3Enable", 
                        Zero
                    }
                }
            })
            Local0 = M017 (RPB, RPD, RPF, 0x19, Zero, 0x08)
            If ((M017 (Local0, Zero, Zero, 0x08, 0x08, 0x18) == 0x00010802))
            {
                DerefOf (DerefOf (PDSD [One]) [Zero]) [One]
                     = One
            }
            Else
            {
                DerefOf (DerefOf (PDSD [One]) [Zero]) [One]
                     = Zero
            }

            M460 ("    - StorageD3Enable:%d\n", DerefOf (DerefOf (DerefOf (PDSD [One]) [Zero]
                ) [One]), Zero, Zero, Zero, Zero, Zero)
            Return (PDSD) /* \_SB_.PCI0.GPP7.DEV0._DSD.PDSD */
        }
    }
}

