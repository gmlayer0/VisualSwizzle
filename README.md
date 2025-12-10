# Matrix Bank Conflict Visualizer / 矩阵 Bank 冲突可视化工具

[English](#english) | [中文](#chinese)

---

<a name="english"></a>
## English Description

### Introduction
The **Matrix Bank Conflict Visualizer** is a Python-based tool designed to help developers and hardware architects visualize memory access patterns and potential bank conflicts in matrix operations. It simulates how matrix elements are mapped to memory banks and highlights conflicts when multiple elements accessed in parallel map to the same bank.

This tool is particularly useful for optimizing memory layouts (like Swizzling) for hardware accelerators (e.g., GPUs, TPUs, or custom systolic arrays) where high-bandwidth memory access is critical.

### Features
*   **Configurable Matrix Dimensions**: Set Rows, Columns, and Stride.
*   **Customizable Compute Block**: Define the size of the compute unit (`cRows` x `cCols`) accessing memory each cycle.
*   **Multiple Addressing Schemes**:
    *   **Linear**: Standard row-major mapping.
    *   **XOR Swizzle**: Reduces column-access conflicts using XOR logic.
    *   **Cyclic Shift**: Simple row-based cyclic shifting.
    *   **SMB Swizzle**: A configurable swizzle logic based on parameters `S` (Shift), `M` (Mask Shift), and `B` (Bank Bits).
*   **Interactive GUI**: 
    *   **Matplotlib Version**: Lightweight, standard plotting library.
    *   **PyQtGraph Version**: High-performance rendering, better suited for larger matrices or smoother interaction.
*   **Visual Feedback**:
    *   **Bank Mapping View**: Shows which bank every element of the matrix belongs to.
    *   **Conflict Heatmap**: Displays the intensity of bank conflicts for each compute block.

### Requirements
*   Python 3.x
*   `matplotlib`
*   `numpy`
*   `PyQt5` (for Qt version)
*   `pyqtgraph` (for Qt version)

### Installation & Usage

1.  **Clone the repository** (or download the source code).
2.  **Install dependencies**:
    ```bash
    pip install -r requirements.txt
    ```
3.  **Run the visualizer**:

    *   **Matplotlib Version**:
        ```bash
        python plot_visualizer.py
        ```
    
    *   **PyQtGraph Version (Recommended)**:
        ```bash
        python qt_visualizer.py
        ```

### Swizzle Logic (SMB)
The SMB Swizzle implements the following logic to calculate the swizzled address:
```python
shifted_addr = addr >> S
mask = (1 << B) - 1
shifted_mask = mask << M
swizzled_addr = addr ^ (shifted_addr & shifted_mask)
```
Where `addr` is the linear byte address, and `S`, `M`, `B` are configurable parameters.

---

<a name="chinese"></a>
## 中文说明

### 简介
**矩阵 Bank 冲突可视化工具 (Matrix Bank Conflict Visualizer)** 是一个基于 Python 的工具，旨在帮助开发者和硬件架构师可视化矩阵运算中的访存模式及潜在的 Bank 冲突。它模拟了矩阵元素如何映射到存储 Bank，并高亮显示当多个并行访问的元素映射到同一个 Bank 时的冲突情况。

该工具非常适合用于优化硬件加速器（如 GPU、TPU 或自定义脉动阵列）的存储布局（例如设计 Swizzling 方案），因为在这些场景中，高带宽访存至关重要。

### 主要功能
*   **可配置矩阵尺寸**：支持自定义行数 (Rows)、列数 (Cols) 和 跨度 (Stride)。
*   **自定义运算块**：定义每个周期并行访问内存的运算单元大小 (`cRows` x `cCols`)。
*   **多种地址映射方案**：
    *   **Linear (线性)**：标准的行优先映射。
    *   **XOR Swizzle**：使用异或逻辑减少列访问冲突。
    *   **Cyclic Shift (循环移位)**：基于行的简单循环移位。
    *   **SMB Swizzle**：基于 `S` (位移)、`M` (掩码位移) 和 `B` (Bank 位宽) 参数的可配置 Swizzle 逻辑。
*   **交互式 GUI**：
    *   **Matplotlib 版本**：轻量级，标准的绘图库。
    *   **PyQtGraph 版本**：高性能渲染，更适合大矩阵或更流畅的交互。
*   **可视化反馈**：
    *   **Bank 映射图**：展示矩阵中每个元素所属的 Bank ID。
    *   **冲突热力图**：展示每个运算块产生的 Bank 冲突强度。

### 环境要求
*   Python 3.x
*   `matplotlib`
*   `numpy`
*   `PyQt5` (仅 Qt 版本需要)
*   `pyqtgraph` (仅 Qt 版本需要)

### 安装与运行

1.  **获取代码**：克隆仓库或下载源代码。
2.  **安装依赖**：
    ```bash
    pip install -r requirements.txt
    ```
3.  **运行可视化工具**：

    *   **Matplotlib 版本**：
        ```bash
        python plot_visualizer.py
        ```

    *   **PyQtGraph 版本 (推荐)**：
        ```bash
        python qt_visualizer.py
        ```

### SMB Swizzle 逻辑详解
SMB Swizzle 实现了如下逻辑来计算转换后的地址：
```python
shifted_addr = addr >> S          # 地址右移 S 位
mask = (1 << B) - 1               # 创建 B 位宽的掩码
shifted_mask = mask << M          # 将掩码左移 M 位
swizzled_addr = addr ^ (shifted_addr & shifted_mask) # 异或操作
```
其中 `addr` 为线性字节地址，`S`, `M`, `B` 为可配置参数，通常用于打乱地址位以分散 Bank 访问。
