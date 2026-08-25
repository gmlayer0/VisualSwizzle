# VisualSwizzle

VisualSwizzle 是一个单文件浏览器工具，用于查看 NPU SRAM Swizzle 原语及其 Bank 冲突。模型采用字节寻址，只改变 `addr(14, 5)`，保留低 5 位和每个 32 KiB 区域以上的地址位。

## 运行

工具仅依赖 Python 3。

```bash
python visual_swizzle.py
```

服务默认使用 `http://127.0.0.1:8765`。如果端口被占用，会继续尝试后续端口，并自动打开浏览器。其他常用选项如下：

```bash
python visual_swizzle.py --host 0.0.0.0 --port 8765 --no-browser
python visual_swizzle.py --self-test
```

## 模型

- 输入地址和行跨度均以字节为单位。
- 一条 SRAM 请求对应一个 32B 字。Bank 冲突按请求统计，不按元素统计。
- 对于 4B、2B 和 1B 元素，每拍访问 8 x 32B。
- 对于 0.5B 元素，每拍访问 8 x 64B。
- 当前拍视图和映射图的悬浮详情会显示每条请求覆盖的元素范围。
- `maxMask` 固定为 8，与硬件配置一致。

默认布局包含 32 个 Bank，行跨度为 256B，参数为 `M=7, B=1, S=3`。每个 8 x 32B 块均无冲突；任意水平连续四块都会恰好覆盖全部 32 个 Bank。该配置可简化为 `addr[7] ^= addr[10]`，只改变一个地址位，且地址始终留在原来的 256B 对齐窗口内。

“搜索最优 M/B/S”会穷举所有非劣、可逆且能影响 Bank 映射的配置，并加入一个标准的 `B=0` 恒等映射。搜索首先降低每拍最坏 Bank 峰值，然后提高连续四块覆盖率并减少总冲突。性能相同时，优先选择更小的对齐重排窗口、更少的 XOR 位和更小的移位。

实现等价于以下硬件原语：

```scala
val localAddr = addr(14, 5)
val shiftedAddr = localAddr >> S(3, 0)
val lowMask = ((1.U(8.W) << B(3, 0)) - 1.U)(7, 0)
val mask = (lowMask.pad(10) << (M(3, 0) - 5.U))(9, 0)
Cat(addr(addr.getWidth - 1, 15), localAddr ^ (shiftedAddr & mask), addr(4, 0))
```

对于整数形式的字节地址，等价表达式为：

```text
local = (addr >> 5) & 0x3FF
mask = ((((1 << B) - 1) & 0xFF) << ((M - 5) & 0xF)) & 0x3FF
outByte = (addr & ~0x7FE0) | ((local ^ ((local >> S) & mask)) << 5)
```

该表达式只替换字节地址的 `[14:5]`；字节内偏移 `[4:0]` 和区域地址 `[W-1:15]` 保持不变。
