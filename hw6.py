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

if __name__ == "__main__":
    fs = ToyFS()
    print(len(fs.disk))
    print(struct.unpack_from("<7I", fs.disk, 0))