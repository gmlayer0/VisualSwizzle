import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.widgets import TextBox, Button, RadioButtons
import numpy as np

# --- Logic Classes ---

class BankMapper:
    """
    Handles address mapping and bank calculation.
    """
    def __init__(self, rows: int, cols: int, stride: int, 
                 element_size: int = 8, bank_width: int = 8, num_banks: int = 32):
        self.rows = rows
        self.cols = cols
        self.stride = stride
        self.element_size = element_size
        self.bank_width = bank_width
        self.num_banks = num_banks

    def get_address(self, row: int, col: int) -> int:
        return (row * self.stride + col) * self.element_size

    def get_bank(self, row: int, col: int) -> int:
        addr = self.get_address(row, col)
        return (addr // self.bank_width) % self.num_banks

class XorMapper(BankMapper):
    def get_bank(self, row, col):
        linear_bank = super().get_bank(row, col)
        return linear_bank ^ (row % self.num_banks)

class CyclicMapper(BankMapper):
    def get_bank(self, row, col):
        linear_bank = super().get_bank(row, col)
        return (linear_bank + row) % self.num_banks

class SMBMapper(BankMapper):
    """
    Implements Swizzle(addr, S, B, M).
    """
    def __init__(self, rows, cols, stride, S: int, B: int, M: int, **kwargs):
        super().__init__(rows, cols, stride, **kwargs)
        self.S = S
        self.B = B
        self.M = M
    
    def get_bank(self, row, col):
        # 1. Get Linear Address (byte address)
        addr = self.get_address(row, col)
        
        # 2. Apply Swizzle Logic
        # uint64_t shiftedAddr = addr >> S;
        shifted_addr = addr >> self.S
        
        # uint64_t mask = ((1ull << B) - 1);
        mask = (1 << self.B) - 1
        
        # uint64_t shiftedMask = mask << M;
        shifted_mask = mask << self.M
        
        # addr = addr ^ (shiftedAddr & shiftedMask);
        swizzled_addr = addr ^ (shifted_addr & shifted_mask)
        
        # 3. Map to Bank ID
        return (swizzled_addr // self.bank_width) % self.num_banks

class VisualizerLogic:
    @staticmethod
    def generate_bank_map(mapper):
        bank_map = np.zeros((mapper.rows, mapper.cols), dtype=int)
        for r in range(mapper.rows):
            for c in range(mapper.cols):
                bank_map[r, c] = mapper.get_bank(r, c)
        return bank_map

    @staticmethod
    def analyze_conflicts(mapper, c_rows, c_cols):
        block_rows = (mapper.rows + c_rows - 1) // c_rows
        block_cols = (mapper.cols + c_cols - 1) // c_cols
        
        conflict_map = np.zeros((block_rows, block_cols), dtype=int)
        max_conflict = 0
        
        for br in range(block_rows):
            for bc in range(block_cols):
                r_start = br * c_rows
                c_start = bc * c_cols
                r_end = min(r_start + c_rows, mapper.rows)
                c_end = min(c_start + c_cols, mapper.cols)
                
                banks_accessed = []
                for r in range(r_start, r_end):
                    for c in range(c_start, c_end):
                        banks_accessed.append(mapper.get_bank(r, c))
                
                if banks_accessed:
                    from collections import Counter
                    counts = Counter(banks_accessed)
                    this_conflict = max(counts.values())
                    conflict_map[br, bc] = this_conflict
                    max_conflict = max(max_conflict, this_conflict)
        
        return conflict_map, max_conflict

# --- GUI Class using Matplotlib Widgets ---

class MatplotlibVisualizer:
    def __init__(self):
        # Default Parameters
        self.params = {
            'rows': 32,
            'cols': 32,
            'stride': 128,
            'c_rows': 8,
            'c_cols': 4,
            'S': 5,
            'M': 5,
            'B': 3
        }
        
        # Setup Figure and Layout
        self.fig = plt.figure(figsize=(16, 9), dpi=90)
        self.fig.canvas.manager.set_window_title('Matrix Bank Conflict Visualizer')
        # self.fig.canvas.manager.full_screen_toggle()
        
        gs = self.fig.add_gridspec(1, 2, width_ratios=[1, 4])
        
        # --- Control Panel (Left) ---
        left_margin = 0.05
        widget_width = 0.15
        start_y = 0.94
        spacing = 0.05
        
        self.widgets = {}
        
        def add_text_box(key, label, initial, y_pos):
            ax = self.fig.add_axes([left_margin + 0.05, y_pos, 0.1, 0.035])
            tb = TextBox(ax, label, initial=str(initial), label_pad=0.05)
            self.widgets[key] = tb
            return y_pos - spacing

        curr_y = start_y
        
        # Matrix Params
        self.fig.text(left_margin, curr_y, "Matrix Params", fontweight='bold', fontsize=11)
        curr_y -= 0.04 # Space for title
        
        curr_y = add_text_box('rows', 'Rows: ', self.params['rows'], curr_y)
        curr_y = add_text_box('cols', 'Cols: ', self.params['cols'], curr_y)
        curr_y = add_text_box('stride', 'Stride: ', self.params['stride'], curr_y)
        
        curr_y -= 0.02 # Extra spacing
        
        # Block Size
        self.fig.text(left_margin, curr_y, "Block Size", fontweight='bold', fontsize=11)
        curr_y -= 0.04 # Space for title
        
        curr_y = add_text_box('c_rows', 'cRows: ', self.params['c_rows'], curr_y)
        curr_y = add_text_box('c_cols', 'cCols: ', self.params['c_cols'], curr_y)
        
        curr_y -= 0.02 # Extra spacing
        
        # SMB Swizzle Params
        self.fig.text(left_margin, curr_y, "SMB Swizzle Params", fontweight='bold', fontsize=11)
        curr_y -= 0.04 # Space for title

        curr_y = add_text_box('S', 'S: ', self.params['S'], curr_y)
        curr_y = add_text_box('M', 'M: ', self.params['M'], curr_y)
        curr_y = add_text_box('B', 'B: ', self.params['B'], curr_y)

        # Mapper Type
        curr_y -= 0.02
        ax_radio = self.fig.add_axes([left_margin, curr_y - 0.15, 0.15, 0.15])
        ax_radio.set_facecolor(self.fig.get_facecolor())
        ax_radio.set_title("Swizzle Scheme")
        self.widgets['mapper'] = RadioButtons(ax_radio, ('Linear', 'SMB Swizzle', 'XOR Swizzle', 'Cyclic Shift'))
        
        # Update Button
        ax_btn = self.fig.add_axes([left_margin, 0.08, 0.15, 0.06])
        self.widgets['btn'] = Button(ax_btn, 'Visualize', hovercolor='0.975')
        self.widgets['btn'].on_clicked(self.update_plot)
        
        # Status Text
        self.status_text = self.fig.text(left_margin, 0.02, "Ready", fontsize=10, color='blue', wrap=True)

        # --- Plot Areas (Right) ---
        gs_right = gs[1].subgridspec(1, 2, width_ratios=[2, 1], wspace=0.3)
        self.ax_map = self.fig.add_subplot(gs_right[0])
        self.ax_conflict = self.fig.add_subplot(gs_right[1])
        
        self.update_plot(None)

    def get_mapper_instance(self):
        try:
            rows = int(self.widgets['rows'].text)
            cols = int(self.widgets['cols'].text)
            stride = int(self.widgets['stride'].text)
            mode = self.widgets['mapper'].value_selected
            
            S = int(self.widgets['S'].text)
            M = int(self.widgets['M'].text)
            B = int(self.widgets['B'].text)
        except ValueError:
            raise ValueError("Invalid integer input")
        
        if mode == "Linear":
            return BankMapper(rows, cols, stride)
        elif mode == "SMB Swizzle":
            return SMBMapper(rows, cols, stride, S, B, M)
        elif mode == "XOR Swizzle":
            return XorMapper(rows, cols, stride)
        elif mode == "Cyclic Shift":
            return CyclicMapper(rows, cols, stride)
        else:
            return BankMapper(rows, cols, stride)

    def update_plot(self, event):
        try:
            # Parse inputs & check validity
            try:
                c_rows = int(self.widgets['c_rows'].text)
                c_cols = int(self.widgets['c_cols'].text)
                mapper = self.get_mapper_instance()
            except ValueError as e:
                self.status_text.set_text("Error: Check inputs. Must be integers.")
                self.status_text.set_color("red")
                self.fig.canvas.draw_idle()
                return

            # Calculations
            bank_map = VisualizerLogic.generate_bank_map(mapper)
            conflict_map, max_conflict = VisualizerLogic.analyze_conflicts(mapper, c_rows, c_cols)
            
            # --- Plot 1: Matrix Bank Map ---
            self.ax_map.clear()
            cmap = plt.get_cmap('rainbow', mapper.num_banks)
            norm = mcolors.BoundaryNorm(np.arange(-0.5, mapper.num_banks + 0.5, 1), cmap.N)
            
            im = self.ax_map.imshow(bank_map, cmap=cmap, norm=norm, aspect='equal')
            for i in range(bank_map.shape[0]):
                for j in range(bank_map.shape[1]):
                    val = bank_map[i, j]
                    text_color = 'black'
                    self.ax_map.text(j, i, str(val), ha='center', va='center', 
                                     color=text_color, fontsize=8)
            
            # Grid lines
            for c in range(0, mapper.cols + 1, c_cols):
                self.ax_map.axvline(x=c - 0.5, color='white', linewidth=0.5, linestyle='--')
            for r in range(0, mapper.rows + 1, c_rows):
                self.ax_map.axhline(y=r - 0.5, color='white', linewidth=0.5, linestyle='--')
            
            title_extra = ""
            if isinstance(mapper, SMBMapper):
                title_extra = f"\nSMB Swizzle (S={mapper.S}, M={mapper.M}, B={mapper.B})"
            
            self.ax_map.set_title(f'Matrix Bank Mapping\n{mapper.rows}x{mapper.cols}, Stride: {mapper.stride}{title_extra}')
            self.ax_map.set_xlabel('Column')
            self.ax_map.set_ylabel('Row')
            
            # --- Plot 2: Conflict Heatmap ---
            self.ax_conflict.clear()
            cmap_conflict = plt.get_cmap('Reds')
            norm_c = mcolors.Normalize(vmin=1, vmax=max(2, max_conflict))
            
            im_c = self.ax_conflict.imshow(conflict_map, cmap=cmap_conflict, norm=norm_c, aspect='equal')
            
            self.ax_conflict.set_title(f'Conflict Intensity\nMax: {max_conflict} per block')
            self.ax_conflict.set_xlabel('Block Col')
            self.ax_conflict.set_ylabel('Block Row')
            
            # Annotate
            rows_c, cols_c = conflict_map.shape
            if rows_c <= 20 and cols_c <= 20:
                for i in range(rows_c):
                    for j in range(cols_c):
                        val = conflict_map[i, j]
                        text_color = 'white' if val > (max_conflict/2 + 0.5) else 'black'
                        self.ax_conflict.text(j, i, str(val), ha='center', va='center', 
                                            color=text_color, fontsize=8)
            
            self.status_text.set_text(f"Success! Max Conflict: {max_conflict}")
            self.status_text.set_color("green")
            
            self.fig.canvas.draw_idle()
            
        except Exception as e:
            self.status_text.set_text(f"Error: {str(e)}")
            self.status_text.set_color("red")
            print(f"Error details: {e}")

if __name__ == "__main__":
    app = MatplotlibVisualizer()
    plt.show()
