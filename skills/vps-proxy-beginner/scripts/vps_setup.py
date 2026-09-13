#!/usr/bin/env python3
"""受限的新机 S-UI 配置器。默认只校验；自动识别已授权新机的受支持系统。

collect 在本人电脑的全新私有目录收集资料；deploy 在 VPS 上运行。
不接受命令行密码，不执行第三方安装脚本，不修改已有 S-UI。
"""
import argparse
import csv
import getpass
import hashlib
import http.cookiejar
import ipaddress
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import secrets
import shutil
import socket
import ssl
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.parse
import urllib.request
import uuid

VERSION = "v1.6.0"
DIGEST = "60dbad71f31121ec4705470e4671cb93d30b3bb2e619884816c75388d386eb76"
URL = "https://github.com/alireza0/s-ui/releases/download/v1.6.0/s-ui-linux-amd64.tar.gz"
PACKAGE = Path(__file__).resolve().parents[1]
DEST = Path("/usr/local/s-ui")
UNIT = Path("/etc/systemd/system/s-ui.service")
SUPPORTED = {"debian": {"12", "13"}, "ubuntu": {"22.04", "24.04"}, "rocky": {"9"}}


def detect_system(text, machine):
    # 解析数据而不是 source/eval os-release；不按邮件或 ID_LIKE 猜兼容。
    fields = {}
    for line in text.splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            fields[k] = v.strip().strip('\"').strip("'")
    distro, version = fields.get("ID"), fields.get("VERSION_ID", "")
    key = version.split(".")[0] if distro == "rocky" else version
    require(distro in SUPPORTED and key in SUPPORTED[distro], "系统尚未适配；停止写入，由 Agent 核验，不自动重装")
    require(machine == "x86_64", "CPU 架构尚未适配；不能使用 amd64 包")
    return {"id": distro, "version": version, "package_manager": "dnf" if distro == "rocky" else "apt-get"}


def require(value, message):
    if not value:
        raise ValueError(message)


def run(argv, **kwargs):
    # 子进程输出不送到聊天/控制台；失败仅显示步骤名，避免日志带凭据。
    p = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       timeout=kwargs.pop("timeout", 60), **kwargs)
    if p.returncode:
        raise RuntimeError("命令失败：" + Path(argv[0]).name)
    return p.stdout


def private_dir(path):
    path = Path(path).expanduser().resolve()
    require(not path.is_relative_to(PACKAGE), "真实信息必须保存在发布包之外")
    path.mkdir(mode=0o700, parents=True, exist_ok=False)
    if os.name == "nt":
        rows = list(csv.reader(run(["whoami", "/user", "/fo", "csv", "/nh"]).decode().splitlines()))
        sid = rows[0][-1]
        require(re.fullmatch(r"S-1-[0-9-]+", sid), "无法确认本机用户 SID")
        run(["icacls", str(path), "/inheritance:r", "/grant:r", f"*{sid}:(OI)(CI)F"])
    else:
        path.chmod(0o700)
    return path


def write_private(path, obj):
    # 独占创建，拒绝覆盖、符号链接和已存在文件。
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=2) if not isinstance(obj, str) else obj)


def domain(value):
    require(isinstance(value, str) and len(value) <= 253 and
            re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9.-]*[a-zA-Z0-9])?", value), "域名格式错误")
    require("." in value and not any(value == s or value.endswith("." + s)
            for s in ("example.net", "example.com", "example.org", "invalid", "localhost")), "请替换示例域名")
    require(all(0 < len(x) <= 63 and not x.startswith("-") and not x.endswith("-")
                for x in value.split(".")), "域名格式错误")


def validate(c, deploy=False):
    require(c.get("example_only") is False, "示例不能执行；请在私有副本填写实际资料")
    require(c.get("mode") in ("new", "existing"), "mode 必须是 new 或 existing")
    h = c["ssh"]["host"]
    require(ipaddress.ip_address(h).is_global, "填写供应商分配的真实公网 IP，不能用回环/示例地址")
    for p in (c["ssh"]["port"], c["panel"]["port"], c["panel"]["local_port"]):
        require(type(p) is int and 1 <= p <= 65535, "端口须为 1–65535 的整数")
    require(re.fullmatch(r"[a-z_][a-z0-9_-]*", c["ssh"]["user"]), "SSH 用户名格式错误")
    require(re.fullmatch(r"/(?:[A-Za-z0-9_-]+/)*", c["panel"]["path"]), "面板路径须为 /app/ 形式")
    if deploy:
        require(c["mode"] == "new", "已有服务器配置禁止进入新机部署")
        require(ipaddress.ip_address(h).version == 4, "自动新机路线需要公网 IPv4；IPv6-only 需另行适配")
        require(re.fullmatch(r"SHA256:[A-Za-z0-9+/]{43}", c["ssh"].get("host_key_sha256", "")), "部署前须独立核验 SSH 指纹并保存")
        require((c["panel"]["port"], c["panel"]["path"]) == (2095, "/app/"), "自动新机路线固定面板端口/路径")
        require(c["ssh"]["port"] not in (443, 2095, 2096), "SSH 与节点/面板端口冲突")
        domain(c["reality"]["server_name"])
        require(type(c["tuic"]["enabled"]) is bool, "tuic.enabled 必须为布尔值")
        if c["tuic"]["enabled"]:
            domain(c["tuic"]["server_name"])
            for k in ("certificate_path", "key_path"):
                require(Path(c["tuic"][k]).is_absolute(), "TUIC 证书/私钥须为 VPS 绝对路径")
    return c


def collect(path):
    # 此交互应由本人本地运行，不让 Agent 将密码作为工具输入。
    c = json.loads((PACKAGE / "examples/profile.example.json").read_text(encoding="utf-8"))
    c["mode"] = input("已有节点填 existing；全新 VPS 填 new：").strip()
    c["reported_os"] = input("邮件/控制台的系统名称（如 Rocky-9-x86_64）：").strip()
    c["ssh"]["host"] = input("VPS 公网 IP（不是 127.0.0.1）：").strip()
    c["ssh"]["port"] = int(input("邮件/控制台的 SSH 端口（不要猜 22）：").strip())
    c["ssh"]["user"] = input("SSH 用户名（通常 root，以控制台为准）：").strip()
    c["ssh"]["host_key_sha256"] = input("独立核验的 SSH SHA256 指纹（未核验留空）：").strip()
    if c["mode"] == "existing":
        c["panel"]["port"] = int(input("现有面板端口（不清楚可填 2095 待核验）：").strip())
        c["panel"]["path"] = input("现有面板路径（如 /app/）：").strip()
        c["panel"]["username"] = input("面板用户名（不清楚留空，不能拿 SSH 用户名猜）：").strip()
    c["reality"]["server_name"] = input("现有/已核验 Reality 目标域名（不清楚留空）：").strip()
    c["example_only"] = False
    validate(c)
    out = private_dir(path)
    if c["mode"] == "existing" and c["panel"]["username"]:
        require(sys.stdin.isatty(), "没有安全交互终端；不要通过管道提供面板密码")
        password = getpass.getpass("面板密码（本地隐藏输入，可留空）：")
        if password:
            write_private(out / "panel-password.txt", password)
            c["panel"]["password_file"] = "panel-password.txt"
    write_private(out / "profile.json", c)
    print("私有资料已保存；尚未连接或改动 VPS。SSH 密码请在 SSH 终端输入，不存入此文件。")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("拒绝面板重定向")


class API:
    def __init__(self):
        self.base = "http://127.0.0.1:2095/app/api/"
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()), NoRedirect())

    def call(self, action, data=None):
        request = urllib.request.Request(self.base + action,
            data=None if data is None else urllib.parse.urlencode(data).encode(),
            headers={"Origin": "http://127.0.0.1:2095", "Referer": "http://127.0.0.1:2095/app/"})
        with self.opener.open(request, timeout=20) as r:
            require(r.geturl().startswith(self.base), "面板发生意外重定向")
            result = json.load(r)
        require(result.get("success") is True, "面板 API 拒绝请求；请本地检查，不自动重试写入")
        return result.get("obj")

    def save(self, kind, data):
        return self.call("save", {"object": kind, "action": "new", "data": json.dumps(data)})


def safe_extract(archive, target):
    with tarfile.open(archive, "r:gz") as tf:
        members = tf.getmembers()
        require(sum(m.size for m in members) < 1024 ** 3, "解包大小超过限制")
        names = set()
        for m in members:
            p = PurePosixPath(m.name)
            require(not p.is_absolute() and ".." not in p.parts and p.parts and p.parts[0] == "s-ui"
                    and "\\" not in m.name and (m.isdir() or m.isfile()), "压缩包包含不安全成员")
            require(str(p) not in names, "压缩包成员重复")
            names.add(str(p))
        # 手动创建普通目录/文件；不采用归档属主/权限，不调用 extractall。
        for m in members:
            p = target.joinpath(*PurePosixPath(m.name).parts)
            if m.isdir():
                p.mkdir(parents=True, exist_ok=True, mode=0o700)
            else:
                p.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                with tf.extractfile(m) as src, p.open("xb") as dst:
                    shutil.copyfileobj(src, dst)


def material(c, keys):
    private = keys[0].removeprefix("PrivateKey: ")
    public = keys[1].removeprefix("PublicKey: ")
    require(all(re.fullmatch(r"[A-Za-z0-9_-]{43}", k) for k in (private, public)), "Reality 密钥返回格式变化")
    sid = secrets.token_hex(4)
    tls = [{"name": "skill-reality", "server": {"enabled": True, "reality": {
        "enabled": True, "handshake": {"server": c["reality"]["server_name"], "server_port": 443},
        "private_key": private, "short_id": [sid]}}, "client": {"enabled": True,
        "server_name": c["reality"]["server_name"], "utls": {"enabled": True, "fingerprint": "chrome"},
        "reality": {"enabled": True, "public_key": public, "short_id": sid}}}]
    creds = {"vless": {"uuid": str(uuid.uuid4()), "flow": "xtls-rprx-vision"}}
    if c["tuic"]["enabled"]:
        t = c["tuic"]
        tls.append({"name": "skill-tuic", "server": {"enabled": True, "alpn": ["h3"],
            "certificate_path": t["certificate_path"], "key_path": t["key_path"]}, "client": {
            "enabled": True, "server_name": t["server_name"], "alpn": ["h3"], "insecure": False}})
        creds["tuic"] = {"uuid": str(uuid.uuid4()), "password": secrets.token_urlsafe(32)}
    return tls, creds


def configure(api, c, out):
    for kind in ("inbounds", "clients", "tls"):
        require(not api.call(kind)[kind], "面板已有配置；禁止新机脚本覆盖")
    users = api.call("users")  # v1.6.0 此接口 obj 直接为数组，与 inbounds 接口不同。
    require(len(users) == 1, "管理员状态不是全新默认状态")
    admin = {"username": "owner-" + secrets.token_hex(4), "password": secrets.token_urlsafe(32)}
    write_private(out / "panel-admin.json", admin)  # 先安全保存，避免改密后丢失。
    api.call("changePass", {"id": users[0]["id"], "oldPass": "admin",
             "newUsername": admin["username"], "newPass": admin["password"]})
    api.call("login", {"user": admin["username"], "pass": admin["password"]})
    tls, creds = material(c, api.call("keypairs?k=reality"))
    exports = []
    ids = []
    for index, t in enumerate(tls):
        api.save("tls", t)
        matches = [x for x in api.call("tls")["tls"] if x["name"] == t["name"]]
        require(len(matches) == 1, "TLS 保存后核验失败")
        typ = "vless" if index == 0 else "tuic"
        outbound = {"type": typ, "tag": t["name"], "server": c["ssh"]["host"],
                    "server_port": 443, "tls": t["client"], **creds[typ]}
        inbound = {"type": typ, "tag": t["name"], "listen": "0.0.0.0", "listen_port": 443,
                   "tls_id": matches[0]["id"], "addrs": [], "out_json": outbound}
        if typ == "tuic":
            inbound.update(congestion_control="bbr", zero_rtt_handshake=False)
            outbound.update(congestion_control="bbr", zero_rtt_handshake=False, udp_relay_mode="native")
        api.save("inbounds", inbound)
        found = [x for x in api.call("inbounds")["inbounds"] if x["tag"] == t["name"]]
        require(len(found) == 1, "入站保存后核验失败")
        ids.append(found[0]["id"])
        exports.append(outbound)
    api.save("clients", {"name": "personal", "enable": True, "config": creds, "inbounds": ids,
        "links": [], "volume": 0, "expiry": 0})
    api.save("settings", {"webListen": "127.0.0.1", "subListen": "127.0.0.1"})
    api.call("restartSb", {})
    write_private(out / "client-outbounds.json", {"outbounds": exports})
    # 仅 outbounds 素材，不是可直接运行的全平台配置；Agent 转换/导入后仍须实测。


def deploy(c, archive, output, apply):
    validate(c, deploy=True)
    require(platform.system() == "Linux" and os.geteuid() == 0, "deploy 只能在 VPS Linux root 环境执行")
    osrel = Path("/etc/os-release").read_text()
    system = detect_system(osrel, platform.machine())
    for cmd in ("systemctl", "ss", "nft", "openssl"):
        require(shutil.which(cmd), "缺少依赖：" + cmd + "；先按计划补齐")
    require(not DEST.exists() and not UNIT.exists(), "存在 S-UI 文件/单元；拒绝覆盖，请按恢复或已有节点路径处理")
    listeners = run(["ss", "-H", "-lntu"]).decode()
    require(not re.search(r":(?:443|2095|2096)\s", listeners), "节点或面板端口已有监听")
    require(b"vps_skill_bootstrap" not in run(["nft", "list", "tables"]), "已有引导保护表；请先诊断上次状态")
    if c["tuic"]["enabled"]:
        t = c["tuic"]
        for k in ("certificate_path", "key_path"):
            require(Path(t[k]).is_file(), "TUIC 证书材料尚未准备")
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(t["certificate_path"], t["key_path"])
        run(["openssl", "x509", "-in", t["certificate_path"], "-noout", "-checkend", "86400"])
        run(["openssl", "verify", "-purpose", "sslserver", "-verify_hostname", t["server_name"],
             "-untrusted", t["certificate_path"], t["certificate_path"]])
    context = ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    with socket.create_connection((c["reality"]["server_name"], 443), timeout=15) as raw:
        with context.wrap_socket(raw, server_hostname=c["reality"]["server_name"]):
            pass
    if not apply:
        print("新机预检查通过。未写入；Agent 完成指纹、来源、证书链、目标域名及防火墙核验后才能 --apply。")
        return
    # 先创建私密输出目录，再任何服务器更改。文件存在即拒绝，避免丢失恢复记录。
    out = private_dir(output)
    os.umask(0o077)
    started = False
    stage = "download"
    try:
        with tempfile.TemporaryDirectory(prefix="vps-skill-") as temp:
            temp = Path(temp)
            package = temp / "sui.tar.gz"
            if archive:
                shutil.copyfile(archive, package)
            else:
                with urllib.request.urlopen(URL, timeout=60) as src, package.open("xb") as dst:
                    shutil.copyfileobj(src, dst)
            require(hashlib.sha256(package.read_bytes()).hexdigest() == DIGEST, "发布包 SHA256 不匹配")
            safe_extract(package, temp)
            require((temp / "s-ui/sui").is_file(), "发布包缺少 sui")
            stage = "install-files"
            # 不执行发布包中的脚本或服务文件；使用已审查的最小等效 systemd 单元。
            shutil.copytree(temp / "s-ui", DEST)
        (DEST / "sui").chmod(0o700)
        if shutil.which("restorecon"):
            run(["restorecon", "-RF", str(DEST)])
        actual = run([str(DEST / "sui"), "-v"]).decode()
        require("1.6.0" in actual and "1.14.0" in actual, "实际二进制版本不匹配")
        run([str(DEST / "sui"), "migrate"], cwd=DEST)
        stage = "bootstrap-guard"
        guard = ('add table inet vps_skill_bootstrap\n'
                 'add chain inet vps_skill_bootstrap input { type filter hook input priority -10; policy accept; }\n'
                 'add rule inet vps_skill_bootstrap input iifname != "lo" tcp dport { 2095, 2096 } drop\n')
        run(["nft", "-f", "-"], input=guard.encode())
        write_private(UNIT, "[Unit]\nDescription=S-UI personal proxy\nAfter=network.target\n"
            "[Service]\nType=simple\nWorkingDirectory=/usr/local/s-ui\nExecStart=/usr/local/s-ui/sui\n"
            "UMask=0077\nRestart=on-failure\nRestartSec=10\n[Install]\nWantedBy=multi-user.target\n")
        UNIT.chmod(0o644)
        run(["systemctl", "daemon-reload"])
        started = True
        # 初始化阶段只 start，不 enable；若中断后重启，不会暴露默认密码面板。
        run(["systemctl", "start", "s-ui"])
        stage = "panel-configure"
        api = API()
        for attempt in range(20):
            try:
                api.call("login", {"user": "admin", "pass": "admin"})
                break
            except (OSError, ValueError):
                if attempt == 19:
                    raise RuntimeError("面板初始化登录失败") from None
                time.sleep(1)
        configure(api, c, out)
        stage = "verify-loopback"
        run(["systemctl", "restart", "s-ui"])
        time.sleep(2)
        run(["systemctl", "is-active", "s-ui"])
        listen = run(["ss", "-H", "-lnt"]).decode()
        for port in (2095, 2096):
            rows = [line for line in listen.splitlines() if re.search(rf":{port}\s", line)]
            require(rows and all(f"127.0.0.1:{port}" in row for row in rows), "面板/订阅没有受限到回环，停止服务")
        node_listen = run(["ss", "-H", "-lntu"]).decode()
        require(any(line.startswith("tcp") and re.search(r":443\s", line)
                    for line in node_listen.splitlines()), "VLESS 未监听")
        if c["tuic"]["enabled"]:
            require(any(line.startswith("udp") and re.search(r":443\s", line)
                        for line in node_listen.splitlines()), "TUIC 未监听")
        run(["systemctl", "enable", "s-ui"])
        write_private(out / "result.json", {"server_configured": True, "end_to_end_verified": False,
            "system": system, "tuic_configured": c["tuic"]["enabled"], "note": "待客户端、云/主机防火墙和真实请求验收"})
        print("服务端配置已写入；凭据仅在私密输出目录。尚未完成端到端验收。")
    except Exception:
        if started:
            subprocess.run(["systemctl", "stop", "s-ui"], capture_output=True)
            subprocess.run(["systemctl", "disable", "s-ui"], capture_output=True)
        # 不删除目录、数据库或凭据。保留原现场，拒绝盲目重跑。
        write_private(out / "failure.json", {"stage": stage, "end_to_end_verified": False})
        raise RuntimeError("部署中断于 " + stage + "：已尽力停止并禁用服务；保留文件与引导防护，Agent 应只读诊断后恢复。") from None


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("collect", "check", "deploy"))
    p.add_argument("--config")
    p.add_argument("--output")
    p.add_argument("--archive", help="可选：已经校验并传到 VPS 的官方发布包")
    p.add_argument("--apply", action="store_true", help="仅在用户已授权本轮计划后使用")
    args = p.parse_args()
    if args.action == "collect":
        require(args.output, "collect 需要一个发布包外尚不存在的私有目录")
        collect(args.output)
    else:
        require(args.config, "必须指定私有配置文件")
        c = json.loads(Path(args.config).read_text(encoding="utf-8"))
        validate(c, deploy=args.action == "deploy")
        if args.action == "check":
            print("资料格式通过；未连接服务器，也未验证凭据或节点可用性。")
        else:
            require(not args.apply or args.output, "应用部署必须指定全新私密输出目录")
            deploy(c, args.archive, args.output, args.apply)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
    except Exception:
        print("执行失败；不输出可能含凭据的异常正文。请 Agent 在私密环境定位。", file=sys.stderr)
        sys.exit(1)
