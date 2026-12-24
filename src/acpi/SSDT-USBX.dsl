// USB 供电属性，供 macOS 的 AppleBusPowerController 使用。
// 数值取自 OpenCore / Dortania 通用 USBX 示例（睡眠/唤醒 5V 供电与 2100mA 端口上限）。
DefinitionBlock ("", "SSDT", 2, "HACK", "USBX", 0x00000001)
{
    Scope (\_SB)
    {
        Device (USBX)
        {
            Name (_ADR, Zero)

            Method (_DSM, 4, NotSerialized)
            {
                If (!Arg2)
                {
                    Return (Buffer (One) { 0x03 })
                }

                Return (Package (0x08)
                {
                    "kUSBSleepPowerSupply", 0x13EC,
                    "kUSBSleepPortCurrentLimit", 0x0834,
                    "kUSBWakePowerSupply", 0x13EC,
                    "kUSBWakePortCurrentLimit", 0x0834
                })
            }
        }
    }
}
