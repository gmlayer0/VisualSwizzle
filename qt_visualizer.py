import sys
import numpy as np
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QLineEdit, QPushButton, 
                             QRadioButton, QGroupBox, QGridLayout, QMessageBox,
                             QSplitter, QScrollArea)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QFont
import pyqtgraph as pg
import matplotlib.pyplot as plt

from bank_conflict_model import BankMapper, SMBMapper, XorMapper, CyclicMapper, VisualizerLogic

# --- GUI Class ---

class QtVisualizer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Matrix Bank Conflict Visualizer (PyQtGraph)')
        self.resize(1600, 900)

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

        # Main Layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        
        # Splitter for adjustable sizing between controls and plots
        main_splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(main_splitter)

        # --- Left Panel (Controls + Conflict Plot) ---
        left_splitter = QSplitter(Qt.Vertical)
        left_splitter.setMinimumWidth(120)
        left_splitter.setMaximumWidth(240) # Allow slightly more width for the plot
        
        # 1. Controls (Top Left)
        control_scroll = QScrollArea()
        control_scroll.setWidgetResizable(True)
        control_container = QWidget()
        self.control_layout = QVBoxLayout(control_container)
        self.control_layout.setAlignment(Qt.AlignTop)
        control_scroll.setWidget(control_container)
        
        left_splitter.addWidget(control_scroll)
        
        # 2. Conflict Plot (Bottom Left)
        self.glw_conflict = pg.GraphicsLayoutWidget()
        self.glw_conflict.setBackground('w')
        left_splitter.addWidget(self.glw_conflict)
        
        # Set stretch factors to prioritize Controls
        # Index 0 is Controls, Index 1 is Conflict Plot
        left_splitter.setStretchFactor(0, 0) # 0 means "don't stretch if possible", but here it's more about ratio
        left_splitter.setStretchFactor(1, 1) # Let plot take remaining space
        
        # Ideally, we want controls to have a fixed or minimum height that covers all content
        # But QScrollArea is flexible. Let's set a larger initial size for the top part.
        left_splitter.setSizes([600, 300]) # Give more pixels to the top part initially

        
        # Add left panel to main splitter
        main_splitter.addWidget(left_splitter)

        # --- Right Panel (Bank Map) ---
        self.glw_map = pg.GraphicsLayoutWidget()
        self.glw_map.setBackground('w') # White background
        
        main_splitter.addWidget(self.glw_map)
        main_splitter.setStretchFactor(1, 1) # Right side takes remaining space

        # Initialize Inputs
        self.inputs = {}
        self.radios = {}
        self.setup_controls()
        
        # Initialize Plots
        self.setup_plots()

        # Initial Plot
        self.update_plot()

    def setup_controls(self):
        # Matrix Params
        self.add_group_header("Matrix Params")
        self.add_input('rows', 'Rows:', self.params['rows'])
        self.add_input('cols', 'Cols:', self.params['cols'])
        self.add_input('stride', 'Stride:', self.params['stride'])

        # Block Size
        self.add_group_header("Block Size")
        self.add_input('c_rows', 'cRows:', self.params['c_rows'])
        self.add_input('c_cols', 'cCols:', self.params['c_cols'])

        # SMB Swizzle Params
        self.add_group_header("SMB Swizzle Params")
        self.add_input('S', 'S:', self.params['S'])
        self.add_input('M', 'M:', self.params['M'])
        self.add_input('B', 'B:', self.params['B'])

        # Mapper Type
        self.add_group_header("Swizzle Scheme")
        self.radio_group = QGroupBox()
        radio_layout = QVBoxLayout()
        self.radio_group.setLayout(radio_layout)
        
        options = ['Linear', 'SMB Swizzle', 'XOR Swizzle', 'Cyclic Shift']
        for opt in options:
            rb = QRadioButton(opt)
            if opt == 'Linear':
                rb.setChecked(True)
            self.radios[opt] = rb
            radio_layout.addWidget(rb)
        
        self.control_layout.addWidget(self.radio_group)

        # Visualize Button
        self.btn_visualize = QPushButton("Visualize")
        self.btn_visualize.setStyleSheet("background-color: #e1e1e1; padding: 5px; font-weight: bold;")
        self.btn_visualize.clicked.connect(self.update_plot)
        self.control_layout.addSpacing(10)
        self.control_layout.addWidget(self.btn_visualize)

        # Status
        self.status_label = QLabel("Ready")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet("color: blue;")
        self.control_layout.addSpacing(10)
        self.control_layout.addWidget(self.status_label)

    def add_group_header(self, text):
        label = QLabel(text)
        label.setStyleSheet("font-weight: bold; font-size: 14px; margin-top: 10px;")
        self.control_layout.addWidget(label)

    def add_input(self, key, label_text, initial_value):
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        
        label = QLabel(label_text)
        inp = QLineEdit(str(initial_value))
        
        layout.addWidget(label)
        layout.addWidget(inp)
        
        self.control_layout.addWidget(container)
        self.inputs[key] = inp

    def setup_plots(self):
        # View 1: Matrix Bank Map (Right Panel)
        self.plot_map = self.glw_map.addPlot(title="Matrix Bank Mapping")
        self.plot_map.setAspectLocked(True)
        self.plot_map.invertY(True) # Match matrix coordinates (0,0 at top-left)
        
        self.img_map = pg.ImageItem()
        self.plot_map.addItem(self.img_map)
        
        # View 2: Conflict Heatmap (Bottom Left Panel)
        self.plot_conflict = self.glw_conflict.addPlot(title="Conflict Intensity")
        self.plot_conflict.setAspectLocked(True)
        self.plot_conflict.invertY(True)
        self.plot_conflict.hideAxis('bottom')
        self.plot_conflict.hideAxis('left')
        
        self.img_conflict = pg.ImageItem()
        self.plot_conflict.addItem(self.img_conflict)

        # Placeholders for text items
        self.text_items_map = []
        self.text_items_conflict = []
        
        # Placeholders for grid lines
        self.grid_lines = []

    def get_mapper_instance(self):
        try:
            rows = int(self.inputs['rows'].text())
            cols = int(self.inputs['cols'].text())
            stride = int(self.inputs['stride'].text())
            
            mode = "Linear"
            for name, rb in self.radios.items():
                if rb.isChecked():
                    mode = name
                    break
            
            S = int(self.inputs['S'].text())
            M = int(self.inputs['M'].text())
            B = int(self.inputs['B'].text())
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

    def clear_annotations(self):
        for item in self.text_items_map:
            self.plot_map.removeItem(item)
        self.text_items_map.clear()
        
        for item in self.text_items_conflict:
            self.plot_conflict.removeItem(item)
        self.text_items_conflict.clear()
        
        for item in self.grid_lines:
            self.plot_map.removeItem(item)
        self.grid_lines.clear()

    def update_plot(self):
        try:
            try:
                c_rows = int(self.inputs['c_rows'].text())
                c_cols = int(self.inputs['c_cols'].text())
                mapper = self.get_mapper_instance()
            except ValueError:
                self.status_label.setText("Error: Check inputs. Must be integers.")
                self.status_label.setStyleSheet("color: red;")
                return

            self.clear_annotations()

            # Calculations
            bank_map = VisualizerLogic.generate_bank_map(mapper)
            conflict_map, max_conflict = VisualizerLogic.analyze_conflicts(mapper, c_rows, c_cols)
            
            # --- Plot 1: Matrix Bank Map ---
            
            # Colormap: Rainbow
            pos = np.linspace(0.0, 1.0, mapper.num_banks)
            cmap = plt.get_cmap('rainbow', mapper.num_banks)
            lut = (cmap(np.arange(mapper.num_banks)) * 255).astype(np.uint8)
            
            self.img_map.setImage(bank_map.T, levels=(0, mapper.num_banks))
            self.img_map.setLookupTable(lut)
            
            # Annotations (Bank ID)
            if mapper.rows * mapper.cols <= 10000: # Increased limit for better visibility
                for r in range(mapper.rows):
                    for c in range(mapper.cols):
                        val = bank_map[r, c]
                        text = pg.TextItem(str(val), color='k', anchor=(0.5, 0.5))
                        font = QFont()
                        font.setPointSize(8)
                        text.setFont(font)
                        text.setPos(c + 0.5, r + 0.5)
                        self.plot_map.addItem(text)
                        self.text_items_map.append(text)

            # Grid lines
            pen = pg.mkPen(color=(0, 0, 0, 255), width=3, style=Qt.DashLine)
            for c in range(0, mapper.cols + 1, c_cols):
                line = pg.InfiniteLine(pos=c, angle=90, pen=pen)
                self.plot_map.addItem(line)
                self.grid_lines.append(line)
            for r in range(0, mapper.rows + 1, c_rows):
                line = pg.InfiniteLine(pos=r, angle=0, pen=pen)
                self.plot_map.addItem(line)
                self.grid_lines.append(line)

            title_extra = ""
            # if isinstance(mapper, SMBMapper):
            #     title_extra = f"<br>SMB Swizzle (S={mapper.S}, M={mapper.M}, B={mapper.B})"
            
            self.plot_map.setTitle(f'Matrix Bank Mapping<br>{mapper.rows}x{mapper.cols}, Stride: {mapper.stride}{title_extra}')
            self.plot_map.setLabel('bottom', 'Column')
            self.plot_map.setLabel('left', 'Row')


            # --- Plot 2: Conflict Heatmap ---
            vmin = 1
            vmax = max(2, max_conflict)
            
            cmap_c = plt.get_cmap('Reds')
            n_colors = 256
            lut_c = (cmap_c(np.linspace(0, 1, n_colors)) * 255).astype(np.uint8)
            
            self.img_conflict.setImage(conflict_map.T, levels=(vmin, vmax))
            self.img_conflict.setLookupTable(lut_c)
            
            self.plot_conflict.setTitle(f'Conflict Intensity<br>Max: {max_conflict} per block')
            # self.plot_conflict.setLabel('bottom', 'Block Col')
            # self.plot_conflict.setLabel('left', 'Block Row')

            # Annotations
            rows_c, cols_c = conflict_map.shape
            if rows_c * cols_c <= 2500:
                for r in range(rows_c):
                    for c in range(cols_c):
                        val = conflict_map[r, c]
                        text_color = 'w' if val > (max_conflict/2 + 0.5) else 'k'
                        
                        text = pg.TextItem(str(val), color=text_color, anchor=(0.5, 0.5))
                        font = QFont()
                        font.setPointSize(8)
                        text.setFont(font)
                        text.setPos(c + 0.5, r + 0.5)
                        self.plot_conflict.addItem(text)
                        self.text_items_conflict.append(text)

            self.status_label.setText(f"Success! Max Conflict: {max_conflict}")
            self.status_label.setStyleSheet("color: green;")

        except Exception as e:
            self.status_label.setText(f"Error: {str(e)}")
            self.status_label.setStyleSheet("color: red;")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = QtVisualizer()
    window.show()
    sys.exit(app.exec_())
