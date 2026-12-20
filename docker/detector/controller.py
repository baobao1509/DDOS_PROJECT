import subprocess
import time

T_LIMIT = 0.27
T_BLOCK = 0.5838

TABLE = "ddos_guard"


def decide_action(score):
    if score > T_BLOCK:
        return "BLOCK"
    elif score > T_LIMIT:
        return "LIMIT"
    else:
        return "PASS"


def run_nft(*args):
    cmd = ["nft", *args]
    print("NFT:", " ".join(cmd))
    subprocess.run(cmd, check=True)


def reset_guard():
    # Xóa table cũ nếu tồn tại.
    subprocess.run(
        ["nft", "delete", "table", "inet", TABLE],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )


def apply_limit(source_ip):
    reset_guard()

    run_nft("add", "table", "inet", TABLE)

    run_nft(
        "add", "chain", "inet", TABLE, "input",
        "{", "type", "filter", "hook", "input",
        "priority", "0", ";", "policy", "accept", ";", "}"
    )

    run_nft(
        "add", "rule", "inet", TABLE, "input",
        "ip", "saddr", source_ip,
        "tcp", "dport", "9090",
        "ct", "state", "new",
        "limit", "rate", "5/second",
        "burst", "5", "packets",
        "accept"
    )

    run_nft(
        "add", "rule", "inet", TABLE, "input",
        "ip", "saddr", source_ip,
        "tcp", "dport", "9090",
        "ct", "state", "new",
        "drop"
    )

    print(f"LIMIT applied to {source_ip}")

def apply_block(source_ip):
    reset_guard()

    run_nft("add", "table", "inet", TABLE)

    run_nft(
        "add", "chain", "inet", TABLE, "input",
        "{", "type", "filter", "hook", "input",
        "priority", "0", ";", "policy", "accept", ";", "}"
    )

    run_nft(
        "add", "rule", "inet", TABLE, "input",
        "ip", "saddr", source_ip,
        "drop"
    )

    print(f"BLOCK applied to {source_ip}")
def rollback():
    reset_guard()
    print("ROLLBACK completed")

if __name__ == "__main__":
    # Điểm giả để kiểm tra BLOCK + rollback tự động
    score = 0.70
    source_ip = "172.24.0.3"

    action = decide_action(score)

    print(f"score={score:.4f} -> {action}")

    if action == "LIMIT":
        apply_limit(source_ip)

    elif action == "BLOCK":
        apply_block(source_ip)

    else:
        print("PASS: no firewall action")

    if action in ("LIMIT", "BLOCK"):
        print("Rule active for 10 seconds...")
        time.sleep(10)

        rollback()
