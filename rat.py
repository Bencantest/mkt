import os
import pathlib
import datetime
import glob
import hashlib

def find_inactive_files(directories, creation_days_old=90, access_days_old=30):
    """
    Finds files that are older than a specified number of days (based on creation)
    and have not been accessed in a specified number of days.

    Args:
        directories (list): A list of paths to directories to scan.
        creation_days_old (int): Minimum number of days since a file was created.
        access_days_old (int): Minimum number of days since a file was last accessed.

    Returns:
        list: A list of file paths that meet the inactivity criteria.
    """
    inactive_files = []
    
    creation_threshold = datetime.datetime.now() - datetime.timedelta(days=creation_days_old)
    access_threshold = datetime.datetime.now() - datetime.timedelta(days=access_days_old)

    for directory in directories:
        dir_path = pathlib.Path(directory)
        
        if not dir_path.exists() or not dir_path.is_dir():
            print(f" Warning: Directory '{directory}' does not exist or is not a directory. Skipping...")
            continue

        print(f" Scanning: {dir_path}...")
        for file_path in dir_path.rglob("*"):  # rglob for recursive search
            if file_path.is_file():
                try:
                    stats = file_path.stat()
                    
                    # Get creation time (st_birthtime is on Unix ... st_ctime on Windows)
                    # st_ctime is 'creation time' on Windows ... but 'status change time' on Unix
                    # For cross-platform - used ctime and assume 
                    creation_time = datetime.datetime.fromtimestamp(stats.st_ctime)
                    access_time = datetime.datetime.fromtimestamp(stats.st_atime)
                    
                    if creation_time < creation_threshold and access_time < access_threshold:
                        inactive_files.append(str(file_path))

                except (OSError, PermissionError) as e:
                    print(f" Error accessing {file_path}: {e}")
    
    return inactive_files

def analyze_file(file_path):
    
    file_hash = None
    file_structure = None
    
    try:
        #Generate SHA-256 
        sha256 = hashlib.sha256()
        with open(file_path, 'rb') as f:
            
            while chunk := f.read(8192):
                sha256.update(chunk)
            file_hash = sha256.hexdigest()
        
        with open(file_path, 'rb') as f:
            # Read the first 256 bytes for a quick look at the structure
            file_structure = f.read(256).hex()
    
    except (IOError, PermissionError) as e:
        print(f"Error analyzing {file_path}: {e}")
        return None, None
    
    return file_hash, file_structure

def delete_files_in_batch(file_list):
    
    if not file_list:
        print(" No files to delete.")
        return

    print(f"\n Initiating batch deletion of {len(file_list)} files.")
    confirm = input("Are you sure you want to delete these files? This cannot be undone. (yes/no): ").lower()
    
    if confirm == 'yes':
        deleted_count = 0
        for file_path in file_list:
            try:
                os.remove(file_path)
                print(f" Deleted: {file_path}")
                deleted_count += 1
            except (OSError, PermissionError) as e:
                print(f" Failed to delete {file_path}: {e}")
        print(f"\n Batch deletion complete. Successfully deleted {deleted_count} out of {len(file_list)} files.")
    else:
        print(" Deletion cancelled by user.")

def main():
   
    # Define directories to scan
    home_dir = pathlib.Path.home()
    desktop_dir = home_dir / "Desktop"

    desktop_subdirs = [d for d in desktop_dir.iterdir() if d.is_dir() and any(f.is_file() for f in d.iterdir())]
    
    locations_to_scan = [
        str(home_dir / "Downloads"),
        str(home_dir / "Documents")
    ] + [str(d) for d in desktop_subdirs]
    
    inactive_files = find_inactive_files(locations_to_scan, creation_days_old=90, access_days_old=30)
    
    if not inactive_files:
        print("\n No inactive files found that meet the criteria.")
        return

    print(f"\n Found {len(inactive_files)} inactive files:")
    for i, file in enumerate(inactive_files, 1):
        print(f"{i}. {file}")

    while True:
        action = input("\nWhat would you like to do with these files? (review/delete/exit): ").lower()
        
        if action == 'review':
            print("\n Beginning file review...")
            for file_path in inactive_files:
                file_hash, file_structure = analyze_file(file_path)
                if file_hash and file_structure:
                    print(f"\n--- Analysis of {os.path.basename(file_path)} ---")
                    print(f"Path: {file_path}")
                    print(f"SHA-256 Hash: {file_hash}")
                    print(f"File Structure Snippet (Hex): {file_structure}...")
            print("\n Review complete.")
            break
            
        elif action == 'delete':
            delete_files_in_batch(inactive_files)
            break
            
        elif action == 'exit':
            print(" Exiting program. No action taken.")
            break
            
        else:
            print(" Invalid input. Please enter 'review', 'delete', or 'exit'.")

if __name__ == "__main__":
    main()