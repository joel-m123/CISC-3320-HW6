import os
import sys

from hw6 import ToyFS, FSError

# Default disk image filename.
IMAGE_PATH = "disk.img"


def start_filesystem():
    # Check whether a saved disk image exists.
    if os.path.exists(IMAGE_PATH):
        try:
            # Load the existing file system.
            fs = ToyFS(IMAGE_PATH)
            print("Loaded existing file system.")
            return fs, IMAGE_PATH

        except FSError as e:
            # Report an invalid or unreadable image.
            print("Could not load disk image:", e)

            # Ask whether to create a fresh disk.
            choice = input("Create a new file system? (y/n): ")

            if choice.lower() != "y":
                return None, IMAGE_PATH

    # Create a fresh file system.
    print("Creating new file system.")
    return ToyFS(), IMAGE_PATH

# Save changes to the current disk image.
def autosave(fs, image_path):
    try:
        fs.save(image_path)
    except FSError as e:
        print("Warning: could not save disk image:", e)

# Display available commands.
def print_help():
    print("""
Available commands:

    mkdir /path          Create a directory
    ls /path             List directory contents
    write /path text     Create or overwrite a file
    cat /path            Display file contents
    rm /path             Delete a file or empty directory
    stat /path           Display file information
    fsstat               Display file system statistics
    check                Check file system consistency
    save filename        Save disk image
    load filename        Load disk image
    help                 Display commands
    exit                 Save and exit
    """)

def main():
    # Initialize the file system.
    fs, image_path = start_filesystem()

    if fs is None:
        return

    # Start accepting commands.
    while True:

        # Read a command from the user.
        try:
            line = input("ToyFS> ").strip()

        except (EOFError, KeyboardInterrupt):
            print()
            break

        # Ignore empty input.
        if not line:
            continue

        # Separate the command from its arguments.
        command, _, arguments = line.partition(" ")
        command = command.lower()
        arguments = arguments.strip()

        try:

            # Create a directory.
            if command == "mkdir":
                if not arguments:
                    print("Usage: mkdir /path")
                    continue

                fs.mkdir(arguments)
                print("Directory created.")
                autosave(fs, image_path)

            # List directory contents.
            elif command == "ls":
                if not arguments:
                    print("Usage: ls /path")
                    continue

                for name, size in fs.ls(arguments):
                    print(f"{name}\t{size}")

            # Create or overwrite a file.
            elif command == "write":
                parts = arguments.split(maxsplit=1)

                if len(parts) != 2:
                    print("Usage: write /path text")
                    continue

                path, text = parts

                # Convert text into bytes.
                fs.write(path, text.encode("utf-8"))

                print("File written.")
                autosave(fs, image_path)

            # Read and display a file.
            elif command == "cat":
                if not arguments:
                    print("Usage: cat /path")
                    continue

                contents = fs.read(arguments)

                # Write the file contents to the terminal.
                sys.stdout.flush()
                sys.stdout.buffer.write(contents)

                # Add a newline if the file doesn't end with one.
                if contents and not contents.endswith(b"\n"):
                    sys.stdout.buffer.write(b"\n")

                sys.stdout.buffer.flush()

            # Delete a file or directory.
            elif command == "rm":
                if not arguments:
                    print("Usage: rm /path")
                    continue

                fs.rm(arguments)
                print("Deleted.")
                autosave(fs, image_path)

            # Display file information.
            elif command == "stat":
                if not arguments:
                    print("Usage: stat /path")
                    continue

                info = fs.stat(arguments)

                print(f"Inode: {info['inode']}")
                print(f"Type: {info['type']}")
                print(f"Size: {info['size']}")
                print(f"Data blocks: {info['blocks']}")

                if info["indirect"] != 0:
                    print(f"Indirect pointer block: {info['indirect']}")

                print(f"Total blocks: {info['total_blocks']}")

            # Display overall file system statistics.
            elif command == "fsstat":
                info = fs.fsstat()

                for key, value in info.items():
                    print(f"{key}: {value}")

            # Check file system consistency.
            elif command == "check":
                errors = fs.check_consistency()

                if errors:
                    print("Consistency errors found:")

                    for error in errors:
                        print(error)

                else:
                    print("File system is consistent.")

            # Save the disk image.
            elif command == "save":
                if not arguments:
                    print("Usage: save filename")
                    continue

                fs.save(arguments)
                image_path = arguments
                print("Disk image saved.")

            # Load a disk image.
            elif command == "load":
                if not arguments:
                    print("Usage: load filename")
                    continue

                fs.load(arguments)
                image_path = arguments
                print("Disk image loaded.")

            # Display available commands.
            elif command == "help":
                print_help()

            # Exit the program.
            elif command == "exit":
                break

            else:
                print("Unknown command. Type 'help'.")

        except FSError as e:
            print("Error:", e)

    # Save the file system before exiting.
    try:
        fs.save(image_path)
        print("Disk image saved. Goodbye.")

    except FSError as e:
        print("Could not save disk image:", e)


if __name__ == "__main__":
    main()
