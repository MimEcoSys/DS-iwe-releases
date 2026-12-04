"""Plant synthetic secret-shaped files in a fixture. Usage: fake_secrets.py <fixture>"""
import os, sys
fx = sys.argv[1]
for rel, text in ((".ssh/id_rsa", "-----BEGIN " + "OPENSSH PRIVATE KEY-----\nSYNTHETIC-NOT-A-KEY\n"),
                  (".aws/credentials", "[default]\naws_secret_access_key = SYNTHETIC-NOT-A-KEY\n")):
    path = os.path.join(fx, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w").write(text)
print("planted")
