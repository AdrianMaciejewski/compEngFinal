#Supported instruction: R-type: ADD, SUB, AND, OR, XOR, SLL, SRL, SRA, SLT, SLTU
#                    I-type: ADDI, ANDI, ORI, XORI, SLLI, SRLI, SRAI, SLTI, SLTIU
#                    Load: LW, LI
#                    Store: SW
#                    Branch: BEQ, BNE, BLT, BGE
#                    J-type: JAL

from bitstring import BitArray
import sys, os


### Program counter
pc = 0
### Register File
rd = 0
registerfile = ["0"*32] * 32 # 32 registers of 32 bits each
### Data Memory
data_memory: list[str] = ["0"*8] * 2**20 # 1 MB of data memory, byte-addressable
### Instruction Memory
instruction_memory = ["0"*32] * 1024

def derive_funct3_r(funct3: str, funct7: str) -> str:
    if funct3=="000":
        if funct7=="0000000":
            return "ADD"
        elif funct7=="0100000":
            return "SUB"
        else:
            raise Exception(f"invalid opcode: func7 '{funct7}', line {pc+1}")
    elif funct3=="100":
        return "XOR"
    elif funct3=="110":
        return "OR"
    elif funct3=="111":
        return "AND"
    elif funct3=="001":
        return "SLL"
    elif funct3=="101":
        if funct7=="0000000":
            return "SRL"
        elif funct7=="0100000":
            return "SRA"
        else:
            raise Exception(f"invalid opcode: func7 '{funct7}', line {pc+1}")
    elif funct3=="010":
        return "SLT"
    elif funct3=="011":
        return "SLTU"
    else:
        raise Exception(f"invalid opcode: func3 '{funct3}', line {pc+1}")

def derive_funct3_i(funct3: str, funct7: str) -> str:
    if funct3=="000":
        return "ADD"
    elif funct3=="100":
        return "XOR"
    elif funct3=="110":
        return "OR"
    elif funct3=="111":
        return "AND"
    elif funct3=="001":
        return "SLL"
    elif funct3=="101":
        if funct7=="0000000":
            return "SRL"
        elif funct7=="0100000":
            return "SRA"
        else:
            raise Exception(f"invalid opcode: func7 '{funct7}', line {pc+1}")
    elif funct3=="010":
        return "SLT"
    elif funct3=="011":
        return "SLTU"
    else:
        raise Exception(f"invalid opcode: func3 '{funct3}', line {pc+1}")

def decode_instruction(instruction: str) -> str:
    global rd, registerfile, pc
    
    was_jumped = False
    opcode = instruction[25:]
    if opcode=="0110011": #R-type
        funct7 = instruction[:7]
        rs2 = int(instruction[7:12], 2)
        rs1 = int(instruction[12:17], 2)
        funct3 = instruction[17:20]
        rd = int(instruction[20:25], 2)
        ALUOpcode = derive_funct3_r(funct3, funct7)
        #print(funct7, rs2, rs1, funct3, rd)
        #print(opcode)
        ALU(ALUOpcode, BitArray(bin=registerfile[rs1]).int, BitArray(bin=registerfile[rs2]).int)

    elif opcode=="0010011": #I-type
        funct3 = instruction[17:20]
        rd = int(instruction[20:25], 2)
        rs1 = int(instruction[12:17], 2)
        funct7 = instruction[:7]
        ALUOpcode = derive_funct3_i(funct3, funct7)
        if ALUOpcode in ["SLL", "SRL", "SRA"]: # these functions only use 5 bits for the immidiate, other bits are funct7
            imm = int(instruction[7:12], 2)
            #print(imm)
        else:
            imm = int(instruction[:12], 2)
            if imm & (1 << 11): # sign-extend negative immediate
                imm -= 1 << 12
        ALU(ALUOpcode, BitArray(bin=registerfile[rs1]).int, imm)
    
    elif opcode=="0000011": #Load I-type
        funct3 = instruction[17:20]
        rd = int(instruction[20:25], 2)
        rs1 = int(instruction[12:17], 2)
        imm = int(instruction[:12], 2)
        if imm & (1 << 11): # sign-extend negative immediate
            imm -= 1 << 12
        address = BitArray(bin=registerfile[rs1]).int + imm
        
        # RISC-V loads are little-endian, because program memory is little-endian
        match funct3:
            case "000": #LB
                registerfile[rd] = sign_extend(data_memory[address], 32)
            case "001": #LH
                registerfile[rd] = sign_extend(data_memory[address+1] + data_memory[address], 32)
            case "010": #LW
                registerfile[rd] = data_memory[address+3] + data_memory[address+2] + data_memory[address+1] + data_memory[address]
            case "100": #LBU
                registerfile[rd] = zero_extend(data_memory[address], 32)
            case "101": #LHU
                registerfile[rd] = zero_extend(data_memory[address+1] + data_memory[address], 32)
            case _:
                raise Exception(f"invalid opcode: func3 '{funct3}', line {pc+1}")
    
    elif opcode=="0110111": #Load U-type (LUI)
        rd = int(instruction[20:25], 2)
        imm = int(instruction[:20], 2)
        registerfile[rd] = int_to_twos_complement(imm << 12, 32)
    
    elif opcode=="0010111": # U-Type AUIPC
        rd = int(instruction[20:25], 2)
        imm = int(instruction[:20], 2)
        registerfile[rd] =  int_to_twos_complement(pc * 4 + (imm << 12), 32)
    
    elif opcode=="0100011": #S-type
        funct3 = instruction[17:20]
        rs1 = int(instruction[12:17], 2)
        rs2 = int(instruction[7:12], 2)
        imm_4_0 = instruction[20:25]
        imm_11_5 = instruction[0:7]
        imm = int(imm_11_5 + imm_4_0, 2)
        if imm & (1 << 11): # sign-extend negative immediate
            imm -= 1 << 12
        address =  BitArray(bin=registerfile[rs1]).int + imm
        
        # RISC-V stores are little-endian, because program memory is little-endian
        match funct3:
            case "000": #SB
                data_memory[address] = registerfile[rs2][24:32]
            case "001": #SH
                data_memory[address] = registerfile[rs2][24:32]
                data_memory[address+1] = registerfile[rs2][16:24]
            case "010": #SW
                data_memory[address] = registerfile[rs2][24:32]
                data_memory[address+1] = registerfile[rs2][16:24]
                data_memory[address+2] = registerfile[rs2][8:16]
                data_memory[address+3] = registerfile[rs2][0:8]
            case _:
                raise Exception(f"invalid opcode: func3 '{funct3}', line {pc+1}")
    
    elif opcode=="1100011": #B-type
        funct3 = instruction[17:20]
        rs1 = int(instruction[12:17], 2)
        rs2 = int(instruction[7:12], 2)
        imm_4_1 = instruction[20:24]
        imm_10_5 = instruction[1:7]
        imm_11 = instruction[24]
        imm_12 = instruction[0]
        imm_bin = imm_12 + imm_11 + imm_10_5 + imm_4_1 + "0"
        imm = BitArray(bin=imm_bin).int
        if funct3=="000": #BEQ
            if twos_complement_to_int(registerfile[rs1]) == twos_complement_to_int(registerfile[rs2]):
                pc += (imm // 4)
                was_jumped = True
        elif funct3=="001": #BNE
            if twos_complement_to_int(registerfile[rs1]) != twos_complement_to_int(registerfile[rs2]):
                pc += (imm // 4)
                was_jumped = True
        elif funct3=="100": #BLT
            if twos_complement_to_int(registerfile[rs1]) < twos_complement_to_int(registerfile[rs2]):
                pc += (imm // 4)
                was_jumped = True
        elif funct3=="110": #BLTU
            if to_unsigned(twos_complement_to_int(registerfile[rs1])) < to_unsigned(twos_complement_to_int(registerfile[rs2])):
                pc += (imm // 4)
                was_jumped = True
        elif funct3=="101": #BGE
            if twos_complement_to_int(registerfile[rs1]) >= twos_complement_to_int(registerfile[rs2]):
                pc += (imm // 4)
                was_jumped = True
        elif funct3=="111": #BGEU
            imm = int(imm_bin, 2) # unsigned
            if to_unsigned(twos_complement_to_int(registerfile[rs1])) >= to_unsigned(twos_complement_to_int(registerfile[rs2])):
                pc += (imm // 4)
                was_jumped = True
        else:
            raise Exception(f"invalid opcode: func3 '{funct3}', line {pc+1}")
        
    elif opcode=="1101111": #J-type (JAL)
        rd = int(instruction[20:25], 2)
        imm_19_12 = instruction[12:20]
        imm_11 = instruction[11]
        imm_10_1 = instruction[1:11]
        imm_20 = instruction[0]
        
        imm_bin = imm_20 + imm_19_12 + imm_11 + imm_10_1 + "0"
        imm = BitArray(bin=imm_bin).int
        
        if rd != 0:
            registerfile[rd] = int_to_twos_complement((pc + 1) * 4, 32) # store return address
        pc += imm // 4 # jump
        
        was_jumped = True
        
    elif opcode=="1100111": #JALR
        rd = int(instruction[20:25], 2)
        rs1 = int(instruction[12:17], 2)
        imm_bin = instruction[:12]
        
        imm = BitArray(bin=imm_bin).int
        
        if rd != 0:
            registerfile[rd] = int_to_twos_complement((pc + 1) * 4, 32) # store return address
        pc = (BitArray(bin=registerfile[rs1]).int + imm) // 4
        was_jumped = True        
        
    elif opcode=="1110011": #ECALL
        print("Program exited with ecallasdasdasd")
        if twos_complement_to_int(registerfile[17])==10: #a7==10
            print("Program exited with ecall")
            return False, False

    else:
        raise Exception(f"invalid opcode '{opcode}' in line {pc}")
    return True, was_jumped
    
def ALU(opc: str, a: int, b: int) -> int:
    global registerfile, rd

    if opc=="ADD":
        result = a+b
    elif opc=="SUB":
        result = a-b
    elif opc=="XOR":
        result = a^b
    elif opc=="OR":
        result = a|b
    elif opc=="AND":
        result = a&b
    elif opc=="SLL":
        result = a<<(b & 0x1F)
    elif opc=="SRL":
        result = (a % 0x100000000) >> (b & 0x1F)
    elif opc=="SRA":
        result = a >> (b & 0x1F)
    elif opc=="SLT":
        result = 1 if a<b else 0
    elif opc=="SLTU":
        result = 1 if (a%0x100000000)<(b%0x100000000) else 0
    else:
        raise Exception(f"invalid ALU opcode '{opc}' in line {pc}")
    
    if rd != 0:
        registerfile[rd] = int_to_twos_complement(result, 32)

def write_results(test_name: str):    
    with open("tests/results/"+test_name+".res", "wb") as file:
        for i in range(len(registerfile)):
            reg = registerfile[i]
            file.write(twos_complement_to_int(reg).to_bytes(4, byteorder='little', signed=True))
            #print(f"x{i}:", reg, sep="\t")


def to_unsigned(value: int) -> int:
    """Convert a signed integer to its unsigned 32-bit representation"""
    return value & 0xFFFFFFFF


def load_instruction_memory(path: str, instruction_memory: list):        
    with open(path, "rb") as file:
        data = file.read()
    
    # Assuming each instruction is 4 bytes (32 bits)
    for i in range(0, min(len(data) // 4, 1024)):
        word = data[i*4:(i+1)*4]
        instruction_memory[i] = format(int.from_bytes(word, byteorder='little'), '032b')

def int_to_twos_complement(value, bits):
    """Convert a signed integer to a two's complement binary string of length bits."""
    if value < 0:
        value = (1 << bits) + value   # add 2^bits
    
    return format(value & ((1 << bits) - 1), f"0{bits}b")

def twos_complement_to_int(b):
    """Convert a two's complement binary string to a signed integer."""
    n = len(b)              # number of bits
    value = int(b, 2)       # interpret as unsigned first
    
    if value & (1 << (n - 1)):   # if MSB = 1 → negative number
        value -= 1 << n          # subtract 2^n
    
    return value

def sign_extend(b: str, new_bits: int) -> str:
    """
    Sign-extend a two's complement binary string 'b' to 'new_bits' bits.
    Returns a binary string.
    """
    sign = b[0]  # '0' or '1'
    extension = sign * (new_bits - len(b))
    return extension + b

def zero_extend(b: str, new_bits: int) -> str:
    """
    Zero-extend a binary string 'b' to 'new_bits' bits.
    Returns a binary string.
    """
    extension = "0" * (new_bits - len(b))
    return extension + b


def copy_instruction_memory_to_data_memory(instruction_memory, data_memory):
    """Copy instruction memory to data memory - a.k.a. the program is loaded into data memory"""
    for i in range(len(instruction_memory)):
        instruction = instruction_memory[i]
        instruction = "".join([instruction[0:8], instruction[8:16], instruction[16:24], instruction[24:32]][::-1]) # this is messed up but it works. This is because we reverse bits when loading instructions.
        
        data_memory[i*4] = instruction[0:8]
        data_memory[i*4 + 1] = instruction[8:16]
        data_memory[i*4 + 2] = instruction[16:24]
        data_memory[i*4 + 3] = instruction[24:32]

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: isa_sim.py <binary_input_file>")
        sys.exit(1)

    input_path = sys.argv[1] #R".\tests\task4\t15.bin"
    load_instruction_memory(input_path, instruction_memory)
    copy_instruction_memory_to_data_memory(instruction_memory, data_memory)
    
    is_running = True
    while is_running:
        instruction = instruction_memory[pc]
        is_running, was_jumped = decode_instruction(instruction)
        if not was_jumped:
            pc += 1
    
    test_name = os.path.splitext(os.path.basename(input_path))[0]
    write_results(test_name)