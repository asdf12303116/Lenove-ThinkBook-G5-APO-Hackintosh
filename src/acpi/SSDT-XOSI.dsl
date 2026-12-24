// 仅 DSDT 内的 _OSI 被改名。此表调用系统原生 _OSI，保留其他系统的判定。
// 本机 OSTP() 最后查询 Windows 2015，命中后设置 OSTB 和 TPOS 为 0x70。
DefinitionBlock ("", "SSDT", 2, "HACK", "XOSI", 0x00000001)
{
    Method (XOSI, 1, NotSerialized)
    {
        If (_OSI ("Darwin") && (Arg0 == "Windows 2015"))
        {
            Return (Ones)
        }

        Return (_OSI (Arg0))
    }
}
