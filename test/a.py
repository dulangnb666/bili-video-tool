import base64
from pathlib import Path

# 源文件路径
input_file = r"C:\Users\18528\Desktop\mpv.exe"

# 读取二进制文件
with open(input_file, "rb") as f:
    binary_data = f.read()

# base64编码
mpv_base64 = base64.b64encode(binary_data).decode("utf-8")

# 输出路径：上级目录 mpv_data.py
output_file = Path(__file__).resolve().parent.parent / "mpv_data.py"

# 写入py文件
with open(output_file, "w", encoding="utf-8") as f:
    f.write("# Auto generated file\n")
    f.write("mpv_base64 = '''\n")
    f.write(mpv_base64)
    f.write("\n'''\n")

print(f"[+] 已生成: {output_file}")