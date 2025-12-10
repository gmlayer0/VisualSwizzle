import numpy as np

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

