from .common import make_data_dirs, ensure_usb_storage

def main():
    root = ensure_usb_storage()
    dirs = make_data_dirs()
    print(f"USB verificado: {root}")
    for name, path in dirs.items(): print(f"{name}: {path}")
if __name__ == "__main__": main()
