import os, socket, time
def send(line):
    s = socket.socket(socket.AF_UNIX); s.connect(f'/p/vm/{os.environ.get("VM", "malum-vm")}-serial.sock'); s.sendall(line.encode() + b'\n'); time.sleep(1); s.close()
