# 原始 ACPI 反编译产物

`original/` 保存本机 DSDT 与全部 SSDT 的反编译结果，作为分析和复现的原始依据，**不修改这些文件**。

## 来源与工具

- 原始转储：Windows 下 `acpidump` 得到的 `dsdt.dat`、`ssdt.dat`、`ssdt1.dat` … `ssdt26.dat`；
- 反编译工具：ACPICA `iasl 20250404`；
- 命令：对 DSDT 和每个 SSDT 分别执行 `iasl -d <table>.dat`，生成同名 `.dsl`；
- 原始 `.dat` 含机器相关信息，仅保留在本地，不进入仓库；
- 每张表的长度、OEM ID、修订号和 SHA256 见 [tables.csv](tables.csv)。

## 范围

- 共 28 张表：1 张 DSDT + 27 张 SSDT；
- 仅保存 DSDT/SSDT 的 `.dsl`，不保存其它 ACPI 表（FACP/APIC/IVRS 等）的反编译结果；
- 逐表单独反编译，未做跨表外部引用合并，因此部分 External 对象需要在 iasl 输出中结合其它表阅读。

## 注意

- 这些文件是**原始反编译**结果，不是 OpenCore 要加载的 SSDT；实际加载的补丁表在 `src/acpi/`，编译后位于 `EFI/OC/ACPI/`。
- 不要把这里的全部 `.dsl` 编译后塞进 `EFI/OC/ACPI`，会与固件原表冲突。
