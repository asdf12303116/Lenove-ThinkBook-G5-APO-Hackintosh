// 让本机 DSDT 的 _OSI("Windows ...") 分支在 macOS 下返回真。
// DSDT 中 _OSI 已通过 OpenCore ACPI Patch 改名为 XOSI，仅作用于 DSDT。
// 本机需要它的直接原因：TSOS / TPOS 决定 I2CA 与 PNP0C50 触摸板候选是否启用。
DefinitionBlock ("", "SSDT", 2, "HACK", "XOSI", 0x00000001)
{
    Method (XOSI, 1, NotSerialized)
    {
        If (Arg0 == "Windows 2001")      { Return (One) }
        If (Arg0 == "Windows 2001.1")    { Return (One) }
        If (Arg0 == "Windows 2001 SP1")  { Return (One) }
        If (Arg0 == "Windows 2001 SP2")  { Return (One) }
        If (Arg0 == "Windows 2001 SP3")  { Return (One) }
        If (Arg0 == "Windows 2006")      { Return (One) }
        If (Arg0 == "Windows 2006 SP1")  { Return (One) }
        If (Arg0 == "Windows 2009")      { Return (One) }
        If (Arg0 == "Windows 2012")      { Return (One) }
        If (Arg0 == "Windows 2013")      { Return (One) }
        If (Arg0 == "Windows 2015")      { Return (One) }
        If (Arg0 == "Windows 2016")      { Return (One) }
        If (Arg0 == "Windows 2017")      { Return (One) }
        If (Arg0 == "Windows 2018")      { Return (One) }
        If (Arg0 == "Windows 2019")      { Return (One) }
        If (Arg0 == "Windows 2020")      { Return (One) }
        If (Arg0 == "Windows 2021")      { Return (One) }
        If (Arg0 == "Windows 2022")      { Return (One) }
        Return (Zero)
    }
}
