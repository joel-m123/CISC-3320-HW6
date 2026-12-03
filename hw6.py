import struct

# Disk constants.
BLOCK_SIZE = 256
NUM_BLOCKS = 256
NUM_INODES = 64
INODE_SIZE = 64

# Directory constants.
NUM_DIRECT = 10
DIR_ENTRY_SIZE = 32
MAX_NAME_SIZE = 28

# Disk layout. 
SUPERBLOCK = 0
INODE_BITMAP = 1
DATA_BITMAP = 2
INODE_TABLE = 3
DATA_START = 19

# Calculated constants.
DISK_SIZE = BLOCK_SIZE * NUM_BLOCKS
POINTERS_PER_BLOCK = BLOCK_SIZE // 4
INODES_PER_BLOCK = BLOCK_SIZE // INODE_SIZE
ENTRIES_PER_BLOCK = BLOCK_SIZE // DIR_ENTRY_SIZE
MAX_FILE_SIZE = (NUM_DIRECT + POINTERS_PER_BLOCK) * BLOCK_SIZE
NUM_DATA_BLOCKS = NUM_BLOCKS - DATA_START

# Inode types.
TYPE_FREE = 0
TYPE_FILE = 1
TYPE_DIR = 2
INODE_FORMAT = "<BI10II"

class FSError(Exception):
    pass

class ToyFS:
    def __init__(self):
        # Format the disk.
        self.mkfs()

    def mkfs(self):
        # Assign byte array for disk.
        self.disk = bytearray(DISK_SIZE)

        # Write superblock.
        struct.pack_into(
            "<7I",
            self.disk,
            0,
            BLOCK_SIZE,
            NUM_BLOCKS,
            NUM_INODES,
            INODE_BITMAP,
            DATA_BITMAP,
            INODE_TABLE,
            DATA_START
        )

        # Reserve metadata blocks.
        for i in range(DATA_START):
            self.set_bit(DATA_BITMAP, i, 1)

        # Allocate the root directory's inode and data block.
        root_inode = self.alloc_inode()
        root_block = self.alloc_block()

        # Initialize the root directory's pointers.
        direct = [0] * NUM_DIRECT
        direct[0] = root_block

        # Write the root directory's inode.
        self.write_inode(root_inode, TYPE_DIR, 0, direct, 0)

    # Return a free inode.
    def alloc_inode(self):
        # Find the first free inode.
        for i in range(NUM_INODES):
            if self.get_bit(INODE_BITMAP, i) == 0:
                self.set_bit(INODE_BITMAP, i, 1)
                return i

        raise FSError("no free inodes")

    # Return a free block.
    def alloc_block(self):
        # Find the first free data block.
        for i in range(DATA_START, NUM_BLOCKS):
            if self.get_bit(DATA_BITMAP, i) == 0:
                self.set_bit(DATA_BITMAP, i, 1)

                # Calculate the block's starting byte.
                start = i * BLOCK_SIZE

                # Clear any previous contents.
                self.disk[start:start + BLOCK_SIZE] = bytearray(BLOCK_SIZE)

                return i

        raise FSError("disk full")

    # Mark inode as free.
    def free_inode(self, index):
        self.set_bit(INODE_BITMAP, index, 0)

    # Mark data block as free.
    def free_block(self, index):
        self.set_bit(DATA_BITMAP, index, 0)

    # Get bit from bitmap.
    def get_bit(self, bitmap, index):
        # Find the byte containing the desired bit.
        byte_index = (bitmap * BLOCK_SIZE) + (index // 8)
        # Find the bit's position within that byte.
        bit_index = index % 8

        # Shift the desired bit to the rightmost position and read it.
        return (self.disk[byte_index] >> bit_index) & 1
    
    # Set bit in bitmap.
    def set_bit(self, bitmap, index, value):
        # Find the byte containing the desired bit.
        byte_index = (bitmap * BLOCK_SIZE) + (index // 8)
        # Find the bit's position within that byte.
        bit_index = index % 8

        if value == 1:
            # Set the bit to 1 (occupied).
            self.disk[byte_index] |= (1 << bit_index)
        else:
            # Clear the bit to 0 (free).
            self.disk[byte_index] &= ~(1 << bit_index)

    # Find the starting byte of the inode.
    def inode_offset(self, index):
        return (INODE_TABLE * BLOCK_SIZE) + (index * INODE_SIZE)

    def write_inode(self, index, inode_type, size, direct, indirect):
        # Find the starting byte of the inode.
        offset = self.inode_offset(index)

        # Store inode information as bytes.
        struct.pack_into(
            INODE_FORMAT,
            self.disk,
            offset,
            inode_type,
            size,
            *direct,
            indirect
        )

    def read_inode(self, index):
        # Find the starting byte of the inode.
        offset = self.inode_offset(index)

        # Read inode information from the disk.
        values = struct.unpack_from(INODE_FORMAT, self.disk, offset)

        inode_type = values[0]
        size = values[1]
        direct = list(values[2:12])
        indirect = values[12]

        return inode_type, size, direct, indirect

if __name__ == "__main__":
    fs = ToyFS()

    print(fs.read_inode(0))
    print(fs.get_bit(INODE_BITMAP, 0))
    print(fs.get_bit(DATA_BITMAP, 19))

    print(fs.alloc_inode())
    print(fs.alloc_block())