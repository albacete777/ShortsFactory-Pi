from .hardware import main as hardware
from .storage import main as storage

def main():
    print("== Preflight ShortsFactory-Pi ==")
    hardware()
    storage()
    print("Preflight correcto. Publicación automática aún no está habilitada.")
if __name__ == "__main__": main()
