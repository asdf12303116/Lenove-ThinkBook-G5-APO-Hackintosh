/*
 * Intel ACPI Component Architecture
 * AML/ASL+ Disassembler version 20250404 (64-bit version)
 * Copyright (c) 2000 - 2025 Intel Corporation
 * 
 * Disassembling to symbolic ASL+ operators
 *
 * Disassembly of ssdt8.dat
 *
 * Original Table Header:
 *     Signature        "SSDT"
 *     Length           0x00000D28 (3368)
 *     Revision         0x02
 *     Checksum         0x77
 *     OEM ID           "LENOVO"
 *     OEM Table ID     "CB-01   "
 *     OEM Revision     0x00000001 (1)
 *     Compiler ID      "ACPI"
 *     Compiler Version 0x00040000 (262144)
 */
DefinitionBlock ("", "SSDT", 2, "LENOVO", "CB-01   ", 0x00000001)
{
    External (_SB_.PCI0.GP17.ACP_, DeviceObj)
    External (MICE, FieldUnitObj)

    Scope (\_SB.PCI0.GP17.ACP)
    {
        Name (WOVS, 0x01)
        Method (_WOV, 0, NotSerialized)
        {
            Return (WOVS) /* \_SB_.PCI0.GP17.ACP_.WOVS */
        }

        Name (_DSD, Package (0x02)  // _DSD: Device-Specific Data
        {
            ToUUID ("daffd814-6eba-4d8c-8a91-bc9bbf4aa301") /* Device Properties for _DSD */, 
            Package (0x01)
            {
                Package (0x02)
                {
                    "acp-audio-zsc-enable", 
                    Zero
                }
            }
        })
        Device (HDA0)
        {
            Name (_ADR, One)  // _ADR: Address
            Name (_DSD, Package (0x04)  // _DSD: Device-Specific Data
            {
                ToUUID ("daffd814-6eba-4d8c-8a91-bc9bbf4aa301") /* Device Properties for _DSD */, 
                Package (0x02)
                {
                    Package (0x02)
                    {
                        "acp-audio-device-interface-version", 
                        One
                    }, 

                    Package (0x02)
                    {
                        "acp-audio-device-type", 
                        One
                    }
                }, 

                ToUUID ("dbb8e3e6-5886-4ba6-8795-1319f52a966b") /* Hierarchical Data Extension */, 
                Package (0x01)
                {
                    Package (0x02)
                    {
                        "acp-audio-device-eps", 
                        Package (0x02)
                        {
                            "PE00", 
                            "PE01"
                        }
                    }
                }
            })
            Name (PE00, Package (0x04)
            {
                ToUUID ("daffd814-6eba-4d8c-8a91-bc9bbf4aa301") /* Device Properties for _DSD */, 
                Package (0x03)
                {
                    Package (0x02)
                    {
                        "acp-audio-ep-type", 
                        Zero
                    }, 

                    Package (0x02)
                    {
                        "acp-audio-ep-dsp-offload-supported", 
                        One
                    }, 

                    Package (0x02)
                    {
                        "acp-audio-ep-category", 
                        One
                    }
                }, 

                ToUUID ("dbb8e3e6-5886-4ba6-8795-1319f52a966b") /* Hierarchical Data Extension */, 
                Package (0x02)
                {
                    Package (0x02)
                    {
                        "acp-audio-ep-format", 
                        "EFMT"
                    }, 

                    Package (0x02)
                    {
                        "acp-audio-ep-apo-fx-type", 
                        "EAFX"
                    }
                }
            })
            Name (PE01, Package (0x04)
            {
                ToUUID ("daffd814-6eba-4d8c-8a91-bc9bbf4aa301") /* Device Properties for _DSD */, 
                Package (0x03)
                {
                    Package (0x02)
                    {
                        "acp-audio-ep-type", 
                        Zero
                    }, 

                    Package (0x02)
                    {
                        "acp-audio-ep-dsp-offload-supported", 
                        One
                    }, 

                    Package (0x02)
                    {
                        "acp-audio-ep-category", 
                        0x02
                    }
                }, 

                ToUUID ("dbb8e3e6-5886-4ba6-8795-1319f52a966b") /* Hierarchical Data Extension */, 
                Package (0x02)
                {
                    Package (0x02)
                    {
                        "acp-audio-ep-format", 
                        "EFMT"
                    }, 

                    Package (0x02)
                    {
                        "acp-audio-ep-apo-fx-type", 
                        "EAFX"
                    }
                }
            })
            Name (EFMT, Package (0x02)
            {
                ToUUID ("daffd814-6eba-4d8c-8a91-bc9bbf4aa301") /* Device Properties for _DSD */, 
                Package (0x03)
                {
                    Package (0x02)
                    {
                        "acp-audio-ep-format-max-channels", 
                        0x02
                    }, 

                    Package (0x02)
                    {
                        "acp-audio-ep-format-sampling-frequency", 
                        Package (0x01)
                        {
                            0xBB80
                        }
                    }, 

                    Package (0x02)
                    {
                        "acp-audio-ep-format-bits-per-sample", 
                        Package (0x01)
                        {
                            0x10
                        }
                    }
                }
            })
            Name (EAFX, Package (0x02)
            {
                ToUUID ("daffd814-6eba-4d8c-8a91-bc9bbf4aa301") /* Device Properties for _DSD */, 
                Package (0x04)
                {
                    Package (0x02)
                    {
                        "acp-audio-ep-apo-efx-type", 
                        0x13
                    }, 

                    Package (0x02)
                    {
                        "acp-audio-ep-apo-mfx-type", 
                        Zero
                    }, 

                    Package (0x02)
                    {
                        "acp-audio-ep-apo-sfx-type", 
                        Zero
                    }, 

                    Package (0x02)
                    {
                        "acp-audio-ep-apo-efx-encoder-type", 
                        Zero
                    }
                }
            })
        }

        If ((MICE != 0xAA))
        {
            Device (PDMC)
            {
                Name (_ADR, 0x02)  // _ADR: Address
                Name (_DSD, Package (0x04)  // _DSD: Device-Specific Data
                {
                    ToUUID ("daffd814-6eba-4d8c-8a91-bc9bbf4aa301") /* Device Properties for _DSD */, 
                    Package (0x02)
                    {
                        Package (0x02)
                        {
                            "acp-audio-device-interface-version", 
                            One
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-device-type", 
                            0x02
                        }
                    }, 

                    ToUUID ("dbb8e3e6-5886-4ba6-8795-1319f52a966b") /* Hierarchical Data Extension */, 
                    Package (0x01)
                    {
                        Package (0x02)
                        {
                            "acp-audio-device-eps", 
                            Package (0x01)
                            {
                                "CE00"
                            }
                        }
                    }
                })
                Name (CE00, Package (0x04)
                {
                    ToUUID ("daffd814-6eba-4d8c-8a91-bc9bbf4aa301") /* Device Properties for _DSD */, 
                    Package (0x0C)
                    {
                        Package (0x02)
                        {
                            "acp-audio-ep-type", 
                            One
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-voice-activation-supported", 
                            Zero
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-voice-activation-ddi-version", 
                            0x02
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-voice-activation-agents", 
                            Package (0x02)
                            {
                                0x04, 
                                0x40
                            }
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-mic-startup-silence-supported", 
                            One
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-dsp-offload-supported", 
                            One
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-ultrasound-supported", 
                            Zero
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-software-loopback-supported", 
                            Zero
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-ai-noise-reduction-supported", 
                            Zero
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-default-gain", 
                            Package (0x02)
                            {
                                0x14, 
                                Zero
                            }
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-channel-order", 
                            Package (0x08)
                            {
                                One, 
                                Zero, 
                                Zero, 
                                Zero, 
                                Zero, 
                                Zero, 
                                Zero, 
                                Zero
                            }
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-kws-presets", 
                            Package (0x09)
                            {
                                0x02, 
                                0x50, 
                                Zero, 
                                One, 
                                0x02, 
                                0x0B01, 
                                One, 
                                Zero, 
                                One
                            }
                        }
                    }, 

                    ToUUID ("dbb8e3e6-5886-4ba6-8795-1319f52a966b") /* Hierarchical Data Extension */, 
                    Package (0x03)
                    {
                        Package (0x02)
                        {
                            "acp-audio-ep-format", 
                            "EFMT"
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-apo-fx-type", 
                            "EAFX"
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-mic-array-geometry", 
                            "EMAG"
                        }
                    }
                })
                Name (EFMT, Package (0x02)
                {
                    ToUUID ("daffd814-6eba-4d8c-8a91-bc9bbf4aa301") /* Device Properties for _DSD */, 
                    Package (0x03)
                    {
                        Package (0x02)
                        {
                            "acp-audio-ep-format-max-channels", 
                            0x02
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-format-sampling-frequency", 
                            Package (0x01)
                            {
                                0xBB80
                            }
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-format-bits-per-sample", 
                            Package (0x01)
                            {
                                0x10
                            }
                        }
                    }
                })
                Name (EAFX, Package (0x02)
                {
                    ToUUID ("daffd814-6eba-4d8c-8a91-bc9bbf4aa301") /* Device Properties for _DSD */, 
                    Package (0x04)
                    {
                        Package (0x02)
                        {
                            "acp-audio-ep-apo-efx-type", 
                            Zero
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-apo-mfx-type", 
                            Zero
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-apo-sfx-type", 
                            Zero
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-apo-efx-encoder-type", 
                            Zero
                        }
                    }
                })
                Name (EMAG, Package (0x04)
                {
                    ToUUID ("daffd814-6eba-4d8c-8a91-bc9bbf4aa301") /* Device Properties for _DSD */, 
                    Package (0x09)
                    {
                        Package (0x02)
                        {
                            "acp-audio-ep-mic-array-version", 
                            0x0100
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-mic-array-type", 
                            Zero
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-mic-array-vertical-angle-begin", 
                            0xFFFFEB8C
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-mic-array-vertical-angle-end", 
                            0x1474
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-mic-array-horizontal-angle-begin", 
                            0xFFFFD718
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-mic-array-horizontal-angle-end", 
                            0x28E8
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-mic-array-frequency-band-lo", 
                            0x32
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-mic-array-frequency-band-hi", 
                            0x4E20
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-mic-array-number-of-microphones", 
                            0x02
                        }
                    }, 

                    ToUUID ("dbb8e3e6-5886-4ba6-8795-1319f52a966b") /* Hierarchical Data Extension */, 
                    Package (0x01)
                    {
                        Package (0x02)
                        {
                            "acp-audio-ep-mic-array-mic-coord", 
                            Package (0x02)
                            {
                                "MIC0", 
                                "MIC1"
                            }
                        }
                    }
                })
                Name (MIC0, Package (0x02)
                {
                    ToUUID ("daffd814-6eba-4d8c-8a91-bc9bbf4aa301") /* Device Properties for _DSD */, 
                    Package (0x06)
                    {
                        Package (0x02)
                        {
                            "acp-audio-ep-mic-coord-type", 
                            Zero
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-mic-coord-x", 
                            Zero
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-mic-coord-y", 
                            0xFFE7
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-mic-coord-z", 
                            Zero
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-mic-coord-vertical-angle", 
                            Zero
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-mic-coord-horizontal-angle", 
                            Zero
                        }
                    }
                })
                Name (MIC1, Package (0x02)
                {
                    ToUUID ("daffd814-6eba-4d8c-8a91-bc9bbf4aa301") /* Device Properties for _DSD */, 
                    Package (0x06)
                    {
                        Package (0x02)
                        {
                            "acp-audio-ep-mic-coord-type", 
                            Zero
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-mic-coord-x", 
                            Zero
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-mic-coord-y", 
                            0x19
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-mic-coord-z", 
                            Zero
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-mic-coord-vertical-angle", 
                            Zero
                        }, 

                        Package (0x02)
                        {
                            "acp-audio-ep-mic-coord-horizontal-angle", 
                            Zero
                        }
                    }
                })
            }
        }

        Device (I2SC)
        {
            Name (_ADR, 0x03)  // _ADR: Address
        }

        Device (SDWC)
        {
            Name (_ADR, 0x05)  // _ADR: Address
        }

        Device (SDWS)
        {
            Name (_ADR, 0x06)  // _ADR: Address
        }

        Device (USBS)
        {
            Name (_ADR, 0x07)  // _ADR: Address
        }
    }
}

