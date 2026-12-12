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
DIR_ENTRY_FORMAT = "<28sI"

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
    def __init__(self, image_path=None):
        if image_path is None:
            # Create a formatted disk.
            self.mkfs()

        else:
            # Load an existing disk image.
            self.load(image_path)

    def save(self, image_path):
        try:
            # Open the disk image in binary write mode.
            with open(image_path, "wb") as f:

                # Write the entire simulated disk to the file.
                f.write(self.disk)

        except OSError as e:
            raise FSError(str(e))

    def load(self, image_path):
        try:
            # Open the disk image in binary read mode.
            with open(image_path, "rb") as f:

                # Read the disk image into a temporary bytearray.
                disk = bytearray(f.read())

        except OSError as e:
            raise FSError(str(e))

        # Verify that the disk image is the correct size.
        if len(disk) != DISK_SIZE:
            raise FSError("invalid disk image size")

        # Replace the current disk with the loaded disk.
        self.disk = disk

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

    # Allocate and return the first free inode.
    def alloc_inode(self):
        # Find the first free inode.
        for i in range(NUM_INODES):
            if self.get_bit(INODE_BITMAP, i) == 0:
                self.set_bit(INODE_BITMAP, i, 1)
                return i

        raise FSError("no free inodes")

    # Allocate and return the first free data block.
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

    # Find the starting byte of the directory entry.
    def dir_entry_offset(self, block, slot):
        return (block * BLOCK_SIZE) + (slot * DIR_ENTRY_SIZE)

    def write_dir_entry(self, block, slot, name, inode):
        offset = self.dir_entry_offset(block, slot)

        # Convert the name into bytes.
        name_bytes = name.encode()

        # Check the name's length.
        if len(name_bytes) > MAX_NAME_SIZE:
            raise FSError("name too long")

        # Store the name and inode number.
        struct.pack_into(
            DIR_ENTRY_FORMAT,
            self.disk,
            offset,
            name_bytes,
            inode
        )

    def read_dir_entry(self, block, slot):
        offset = self.dir_entry_offset(block, slot)

        name, inode = struct.unpack_from(
            DIR_ENTRY_FORMAT,
            self.disk,
            offset
        )

        # Remove padding and convert bytes back to a string.
        name = name.rstrip(b"\x00").decode()

        return name, inode


    def find_entry(self, dir_inode, name):
        # Retrieve the directory's inode information.
        inode_type, size, direct, indirect = self.read_inode(dir_inode)

        # Make sure the inode represents a directory.
        if inode_type != TYPE_DIR:
            raise FSError("not a directory")

        # Search through the directory's direct block pointers.
        for block in direct:

            # Skip unallocated block pointers.
            if block == 0:
                continue

            # Search all eight slots within the block.
            for slot in range(ENTRIES_PER_BLOCK):
                entry_name, inode = self.read_dir_entry(block, slot)

                # Return the entry's location and inode if found.
                if entry_name == name:
                    return block, slot, inode

        # No matching entry was found.
        return None

    def find_free_slot(self, dir_inode):
        # Retrieve the directory's inode information.
        inode_type, size, direct, indirect = self.read_inode(dir_inode)

        # Search through allocated directory blocks.
        for block in direct:

            # Skip unallocated block pointers.
            if block == 0:
                continue

            # Search all eight slots within the block.
            for slot in range(ENTRIES_PER_BLOCK):
                name, inode = self.read_dir_entry(block, slot)

                # An empty name indicates an available slot.
                if name == "":
                    return block, slot

        # No available slots were found.
        return None

    def add_dir_entry(self, dir_inode, name, inode):
        # Retrieve the parent directory's inode information.
        inode_type, size, direct, indirect = self.read_inode(dir_inode)

        # Verify that the parent is a directory.
        if inode_type != TYPE_DIR:
            raise FSError("not a directory")

        # Check the maximum name length in bytes.
        if len(name.encode()) > MAX_NAME_SIZE:
            raise FSError("name too long")

        # Reject empty names and names containing null bytes.
        if not name or "\x00" in name:
            raise FSError("invalid name")

        # Prevent duplicate names within the directory.
        if self.find_entry(dir_inode, name) is not None:
            raise FSError("exists")

        # Find an empty slot in an existing directory block.
        location = self.find_free_slot(dir_inode)

        # Allocate another block if all existing slots are occupied.
        if location is None:

            # Search for an unused direct pointer.
            for i in range(NUM_DIRECT):
                if direct[i] == 0:

                    # Allocate a block and store its block number.
                    direct[i] = self.alloc_block()

                    # Use the first slot of the new block.
                    location = (direct[i], 0)
                    break

        # No available slots or direct pointers remain.
        if location is None:
            raise FSError("directory full")

        # Unpack the location into block and slot numbers.
        block, slot = location

        # Store the name and its associated inode number.
        self.write_dir_entry(block, slot, name, inode)

        # Increase the directory size by one entry (32 bytes).
        size += DIR_ENTRY_SIZE

        # Save the updated size and pointers back to the disk.
        self.write_inode(dir_inode, inode_type, size, direct, indirect)

    # Free all data and pointer blocks referenced by an inode.
    def free_inode_blocks(self, direct, indirect):
        # Free all directly referenced data blocks.
        for block in direct:
            if block != 0:
                self.free_block(block)

        # Check whether an indirect pointer block exists.
        if indirect != 0:

            # Find the pointer block's starting byte.
            offset = indirect * BLOCK_SIZE

            # Read all 64 block pointers.
            blocks = struct.unpack_from("<64I", self.disk, offset)

            # Free each referenced data block.
            for block in blocks:
                if block != 0:
                    self.free_block(block)

            # Free the indirect pointer block itself.
            self.free_block(indirect)

    # Write data to a file at the specified path.
    def write(self, path, data):

        # Make sure the data is provided as bytes.
        if not isinstance(data, bytes):
            raise FSError("data must be bytes")

        # Check the maximum supported file size.
        if len(data) > MAX_FILE_SIZE:
            raise FSError("file too large")

        # Find the parent directory and filename.
        parent, name = self.resolve_parent(path)

        # Save a temporary copy in case the operation fails.
        backup = self.disk[:]

        try:
            # Check whether the file already exists.
            entry = self.find_entry(parent, name)

            if entry is None:
                # Allocate an inode for a new file.
                inode = self.alloc_inode()

            else:
                # Retrieve the existing file's inode.
                inode = entry[2]

                inode_type, old_size, old_direct, old_indirect = self.read_inode(inode)

                # Make sure we aren't overwriting a directory.
                if inode_type != TYPE_FILE:
                    raise FSError("not a file")

                # Free the old file's allocated blocks.
                self.free_inode_blocks(old_direct, old_indirect)

            # Calculate how many data blocks are needed.
            num_blocks = (len(data) + BLOCK_SIZE - 1) // BLOCK_SIZE

            # Allocate the required data blocks.
            data_blocks = []

            for i in range(num_blocks):
                data_blocks.append(self.alloc_block())

            # Initialize the direct pointers.
            direct = [0] * NUM_DIRECT

            # Store the first 10 data block numbers.
            for i, block in enumerate(data_blocks[:NUM_DIRECT]):
                direct[i] = block

            # Initialize the indirect pointer.
            indirect = 0

            # Allocate an indirect block if more than 10 data blocks are needed.
            if num_blocks > NUM_DIRECT:

                indirect = self.alloc_block()

                # Get the data blocks that don't fit in direct pointers.
                indirect_blocks = data_blocks[NUM_DIRECT:]

                # Fill the remaining pointer positions with zeros.
                pointer_values = indirect_blocks + [0] * (
                    POINTERS_PER_BLOCK - len(indirect_blocks)
                )

                # Store the indirect pointers in the disk.
                offset = indirect * BLOCK_SIZE

                struct.pack_into(
                    "<64I",
                    self.disk,
                    offset,
                    *pointer_values
                )

            # Copy the file contents into the allocated data blocks.
            for i, block in enumerate(data_blocks):

                # Extract the next 256 bytes.
                chunk = data[i * BLOCK_SIZE:(i + 1) * BLOCK_SIZE]

                # Find the block's starting byte.
                start = block * BLOCK_SIZE

                # Write the data into the disk.
                self.disk[start:start + len(chunk)] = chunk

            # Save the updated inode information.
            self.write_inode(inode, TYPE_FILE, len(data), direct, indirect)

            # Add a directory entry if this is a new file.
            if entry is None:
                self.add_dir_entry(parent, name, inode)

        except FSError:
            # Restore the original disk if anything fails.
            self.disk[:] = backup
            raise

    # Breaks path into its individual components, 
    # ignoring empty parts caused by extra slashes.
    def split_path(self, path):
        # Require an absolute path.
        if not path.startswith("/"):
            raise FSError("absolute path required")

        # Split the path into individual names.
        parts = path.split("/")

        # Remove empty parts caused by extra slashes.
        parts = [part for part in parts if part != ""]

        return parts

    # Find the inode number associated with a 
    # given path.
    def resolve_path(self, path):
        # Split the path into individual names.
        parts = self.split_path(path)

        # Start at the root directory (inode 0).
        current = 0

        # Navigate through each part of the path.
        for name in parts:

            # Search the current directory for the name.
            entry = self.find_entry(current, name)

            # Raise an error if the name does not exist.
            if entry is None:
                raise FSError("name not found")

            # Move to the inode associated with the entry.
            current = entry[2]

        # Return the final inode number.
        return current

    # Find parent directory's inode and the final name in a given path.
    def resolve_parent(self, path):
        # Split the path into individual names.
        parts = self.split_path(path)

        # The root directory has no parent.
        if len(parts) == 0:
            raise FSError("invalid path")

        # Separate the final name from its parent path.
        name = parts[-1]
        parent_path = "/" + "/".join(parts[:-1])

        # Find the parent directory's inode.
        parent = self.resolve_path(parent_path)

        # Verify that the parent is a directory.
        inode_type, size, direct, indirect = self.read_inode(parent)

        if inode_type != TYPE_DIR:
            raise FSError("not a directory")

        # Return the parent's inode number and the final name.
        return parent, name


    def read(self, path):
        # Find the inode associated with the file path.
        inode = self.resolve_path(path)

        # Retrieve the file's inode information.
        inode_type, size, direct, indirect = self.read_inode(inode)

        # Make sure the inode represents a file.
        if inode_type != TYPE_FILE:
            raise FSError("not a file")

        # Calculate how many data blocks the file occupies.
        num_blocks = (size + BLOCK_SIZE - 1) // BLOCK_SIZE

        # Create a list to hold the data block numbers.
        blocks = []

        # Get the first 10 blocks from the direct pointers.
        blocks.extend(direct[:min(num_blocks, NUM_DIRECT)])

        # Check whether the file uses indirect pointers.
        if num_blocks > NUM_DIRECT:

            # Find the starting byte of the indirect pointer block.
            offset = indirect * BLOCK_SIZE

            # Read all 64 block pointers from the disk.
            indirect_blocks = struct.unpack_from(
                "<64I",
                self.disk,
                offset
            )

            # Add the remaining data block numbers.
            blocks.extend(indirect_blocks[:num_blocks - NUM_DIRECT])

        # Create a temporary bytearray for the file contents.
        contents = bytearray()

        # Read each data block in order.
        for block in blocks:

            # Calculate the block's starting byte.
            start = block * BLOCK_SIZE

            # Add the block's contents to our result.
            contents.extend(self.disk[start:start + BLOCK_SIZE])

        # Return exactly the file's original size.
        return bytes(contents[:size])

    def rm(self, path):
        # Find the parent directory and filename.
        parent, name = self.resolve_parent(path)

        # Find the directory entry associated with the file.
        entry = self.find_entry(parent, name)

        # Make sure the file or directory exists.
        if entry is None:
            raise FSError("not found")

        # Retrieve the entry's location and inode number.
        block, slot, inode = entry

        # Retrieve the target inode's information.
        inode_type, size, direct, indirect = self.read_inode(inode)

        # If this is a directory, make sure it is empty.
        if inode_type == TYPE_DIR:

            # Search through all allocated directory blocks.
            for dir_block in direct:
                if dir_block == 0:
                    continue

                # Check every entry in the directory block.
                for dir_slot in range(ENTRIES_PER_BLOCK):
                    entry_name, entry_inode = self.read_dir_entry(
                        dir_block, dir_slot
                    )

                    # Reject deletion if any entry exists.
                    if entry_name != "":
                        raise FSError("directory not empty")

        # Make sure the target is a valid file or directory.
        elif inode_type != TYPE_FILE:
            raise FSError("invalid inode type")

        # Save a copy of the disk before making changes.
        backup = self.disk[:]

        try:
            # Free all data blocks and indirect pointer blocks.
            self.free_inode_blocks(direct, indirect)

            # Mark the inode as available.
            self.free_inode(inode)

            # Clear the directory entry.
            self.write_dir_entry(block, slot, "", 0)

            # Retrieve the parent's updated inode information.
            parent_type, parent_size, parent_direct, parent_indirect = (
                self.read_inode(parent)
            )

            # Reduce the parent directory's size by one entry.
            parent_size -= DIR_ENTRY_SIZE

            # Save the updated parent inode.
            self.write_inode(
                parent,
                parent_type,
                parent_size,
                parent_direct,
                parent_indirect
            )

        except FSError:
            # Restore the original disk if deletion fails.
            self.disk[:] = backup
            raise


    def mkdir(self, path):
        # Find the parent directory and new directory name.
        parent, name = self.resolve_parent(path)

        # Make sure the name does not already exist.
        if self.find_entry(parent, name) is not None:
            raise FSError("exists")

        # Save a temporary copy in case allocation fails.
        backup = self.disk[:]

        try:
            # Allocate an inode and data block for the directory.
            inode = self.alloc_inode()
            block = self.alloc_block()

            # Initialize the directory's direct pointers.
            direct = [0] * NUM_DIRECT
            direct[0] = block

            # Store the new directory's inode.
            self.write_inode(inode, TYPE_DIR, 0, direct, 0)

            # Add the new directory to its parent.
            self.add_dir_entry(parent, name, inode)

        except FSError:
            # Restore the original disk if the operation fails.
            self.disk[:] = backup
            raise

    def ls(self, path):
        # Find the directory's inode number.
        inode = self.resolve_path(path)

        # Retrieve the directory's inode information.
        inode_type, size, direct, indirect = self.read_inode(inode)

        # Make sure the path refers to a directory.
        if inode_type != TYPE_DIR:
            raise FSError("not a directory")

        # Temporary list to store the results.
        entries = []

        # Search through the directory's allocated blocks.
        for block in direct:

            # Skip unallocated block pointers.
            if block == 0:
                continue

            # Read every directory entry in the block.
            for slot in range(ENTRIES_PER_BLOCK):
                name, entry_inode = self.read_dir_entry(block, slot)

                # Skip empty directory entries.
                if name == "":
                    continue

                # Retrieve the entry's inode information.
                entry_type, entry_size, _, _ = self.read_inode(entry_inode)

                # Mark directories with a trailing slash.
                if entry_type == TYPE_DIR:
                    name += "/"
                    entry_size = 0

                # Add the name and size to our results.
                entries.append((name, entry_size))

        # Return the directory contents.
        return entries
    
    def stat(self, path):
        # Find the inode associated with the path.
        inode = self.resolve_path(path)

        # Retrieve the inode's information.
        inode_type, size, direct, indirect = self.read_inode(inode)

        # Determine whether this is a file or directory.
        if inode_type == TYPE_FILE:
            type_name = "file"
        else:
            type_name = "directory"

        # Collect all allocated direct data blocks.
        blocks = []

        for block in direct:
            if block != 0:
                blocks.append(block)

        # Check whether an indirect pointer block exists.
        if indirect != 0:

            # Find the starting byte of the indirect block.
            offset = indirect * BLOCK_SIZE

            # Retrieve the indirect block's pointers.
            indirect_blocks = struct.unpack_from(
                "<64I", self.disk, offset
            )

            # Collect all allocated indirect data blocks.
            for block in indirect_blocks:
                if block != 0:
                    blocks.append(block)

        # Count data blocks and the indirect pointer block.
        total_blocks = len(blocks)

        if indirect != 0:
            total_blocks += 1

        # Return the file or directory's information.
        return {
            "inode": inode,
            "type": type_name,
            "size": size,
            "blocks": blocks,
            "indirect": indirect,
            "total_blocks": total_blocks
        }

    def fsstat(self):
        # Initialize counters.
        used_inodes = 0
        used_blocks = 0
        files = 0
        directories = 0

        # Search through the inode bitmap.
        for i in range(NUM_INODES):

            # Check whether the inode is occupied.
            if self.get_bit(INODE_BITMAP, i) == 1:
                used_inodes += 1

                # Retrieve the inode's type.
                inode_type, _, _, _ = self.read_inode(i)

                # Count files and directories separately.
                if inode_type == TYPE_FILE:
                    files += 1
                elif inode_type == TYPE_DIR:
                    directories += 1

        # Search through the data block bitmap.
        for i in range(DATA_START, NUM_BLOCKS):

            # Check whether the data block is occupied.
            if self.get_bit(DATA_BITMAP, i) == 1:
                used_blocks += 1

        # Calculate available inodes and data blocks.
        free_inodes = NUM_INODES - used_inodes
        free_blocks = NUM_DATA_BLOCKS - used_blocks

        # Return the file system statistics.
        return {
            "used_inodes": used_inodes,
            "free_inodes": free_inodes,
            "used_blocks": used_blocks,
            "free_blocks": free_blocks,
            "files": files,
            "directories": directories
        }
    
    def check_consistency(self):
        # Store all blocks referenced by allocated inodes.
        referenced_blocks = set()

        # Store all blocks marked as occupied in the bitmap.
        allocated_blocks = set()

        # Store any consistency errors we find.
        errors = []

        # Helper to validate and record a block number.
        def record_block(block, source):

            # Zero means the pointer is unused.
            if block == 0:
                return

            # Make sure the block is within the data region.
            if block < DATA_START or block >= NUM_BLOCKS:
                errors.append(f"{source} has invalid block {block}")
                return

            # Check whether another pointer already references it.
            if block in referenced_blocks:
                errors.append(f"block {block} is referenced more than once")
            else:
                referenced_blocks.add(block)

        # Search through every inode.
        for inode in range(NUM_INODES):

            # Skip inodes marked as free.
            if self.get_bit(INODE_BITMAP, inode) == 0:
                continue

            # Retrieve the inode's information.
            inode_type, size, direct, indirect = self.read_inode(inode)

            # Verify that the allocated inode has a valid type.
            if inode_type not in (TYPE_FILE, TYPE_DIR):
                errors.append(f"inode {inode} has invalid type")
                continue

            # Collect all direct data block pointers.
            for block in direct:
                record_block(block, f"inode {inode}")

            # Check whether an indirect pointer exists.
            if indirect != 0:

                # Record the indirect pointer block itself.
                record_block(indirect, f"inode {inode} indirect pointer")

                # Only read the pointer block if its location is valid.
                if DATA_START <= indirect < NUM_BLOCKS:

                    # Find the pointer block's starting byte.
                    offset = indirect * BLOCK_SIZE

                    # Read its 64 block pointers.
                    indirect_blocks = struct.unpack_from(
                        "<64I",
                        self.disk,
                        offset
                    )

                    # Collect all referenced data blocks.
                    for block in indirect_blocks:
                        record_block(block, f"inode {inode} indirect block")

        # Search through the data block bitmap.
        for block in range(DATA_START, NUM_BLOCKS):

            # Record every block marked as occupied.
            if self.get_bit(DATA_BITMAP, block) == 1:
                allocated_blocks.add(block)

        # Find blocks referenced by inodes but marked as free.
        missing = referenced_blocks - allocated_blocks

        for block in sorted(missing):
            errors.append(f"block {block} is referenced but marked free")

        # Find blocks marked occupied but not referenced by inodes.
        leaked = allocated_blocks - referenced_blocks

        for block in sorted(leaked):
            errors.append(f"block {block} is allocated but not referenced")

        # Return all detected errors.
        return errors


if __name__ == "__main__":
    fs = ToyFS()
