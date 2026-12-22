"""The hex that fills the city is a real MIPS32 program. This runs it and prints what it prints."""
import struct
from capstone import Cs, CS_ARCH_MIPS, CS_MODE_MIPS32, CS_MODE_BIG_ENDIAN
from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_BIG_ENDIAN, UC_HOOK_INTR, UcError
from unicorn.mips_const import UC_MIPS_REG_2, UC_MIPS_REG_4, UC_MIPS_REG_PC

TEXT = [0x24020004, 0x3c041001, 0x0000000c, 0x2402000a, 0x0000000c]
DATA = b'Anas Shogdar'.ljust(16, b'\0')
WORDS = [f'{w:08x}' for w in TEXT] + [DATA[i:i+4].hex() for i in range(0, 16, 4)]

def run():
    code = b''.join(struct.pack('>I', w) for w in TEXT)
    for ins in Cs(CS_ARCH_MIPS, CS_MODE_MIPS32 | CS_MODE_BIG_ENDIAN).disasm(code, 0x00400000):
        print(f'{ins.address:08x}  {ins.bytes.hex()}  {ins.mnemonic} {ins.op_str}')
    mu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_BIG_ENDIAN)
    mu.mem_map(0x00400000, 0x1000); mu.mem_write(0x00400000, code)
    mu.mem_map(0x10010000, 0x1000); mu.mem_write(0x10010000, DATA)
    out = []
    def syscall(uc, intno, _):
        v0 = uc.reg_read(UC_MIPS_REG_2)
        if v0 == 4:
            a = uc.reg_read(UC_MIPS_REG_4); s = b''
            while (c := bytes(uc.mem_read(a + len(s), 1))) != b'\0': s += c
            out.append(s.decode())
        elif v0 == 10: uc.emu_stop()
    mu.hook_add(UC_HOOK_INTR, syscall)
    try: mu.emu_start(0x00400000, 0x00400000 + len(code))
    except UcError as e: print('stopped:', e, hex(mu.reg_read(UC_MIPS_REG_PC)))
    return ''.join(out)

if __name__ == '__main__':
    print(' '.join(WORDS)); print('output:', repr(run()))
