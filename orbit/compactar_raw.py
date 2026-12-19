"""Compacta arquivos brutos antigos (>7 dias) em data/raw_in com gzip e registra SHA-256."""
import gzip, hashlib, os, shutil, sys, time

sys.dont_write_bytecode = True
raw_dir = sys.argv[1] if len(sys.argv) > 1 else "data/raw_in"
dias = int(sys.argv[2]) if len(sys.argv) > 2 else 7

if not os.path.isdir(raw_dir):
    sys.exit(0)

limite = time.time() - dias * 86400
manifesto = os.path.join(raw_dir, "RAW_MANIFEST_SHA256.txt")
comprimidos = 0

with open(manifesto, "a", encoding="utf-8") as man:
    for root, _, files in os.walk(raw_dir):
        for fn in sorted(files):
            if fn.endswith(".gz") or fn == "RAW_MANIFEST_SHA256.txt":
                continue
            full = os.path.join(root, fn)
            try:
                st = os.stat(full)
            except OSError:
                continue
            if st.st_mtime < limite:
                h = hashlib.sha256()
                with open(full, "rb") as f_in:
                    for chunk in iter(lambda: f_in.read(65536), b""):
                        h.update(chunk)
                sha_orig = h.hexdigest()
                gz_path = full + ".gz"
                with open(full, "rb") as f_in, gzip.GzipFile(filename=fn, mode="wb", fileobj=open(gz_path, "wb"), mtime=0) as f_gz:
                    shutil.copyfileobj(f_in, f_gz)
                # Verifica integridade do .gz antes de remover o original
                h_chk = hashlib.sha256()
                with gzip.open(gz_path, "rb") as f_chk:
                    for chunk in iter(lambda: f_chk.read(65536), b""):
                        h_chk.update(chunk)
                if h_chk.hexdigest() == sha_orig:
                    os.remove(full)
                    rel = os.path.relpath(gz_path, raw_dir)
                    man.write(f"{sha_orig}  {rel}\n")
                    comprimidos += 1

print(f"Compactacao raw: {comprimidos} arquivo(s) comprimido(s)")
