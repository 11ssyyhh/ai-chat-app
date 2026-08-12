"""在 Windows 上启动可复现的本地 PostgreSQL（嵌入式二进制）。

用法：
    python scripts/start_local_postgres.py [--port 5433] [--db my_legal]

首次运行会从阿里云 Maven 镜像下载 zonky 的 PostgreSQL 16 二进制包，
随后在 data/pgdata 初始化集群并启动服务，最后创建目标数据库。
"""

import argparse
import os
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.request
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PG_VERSION = "16.13.0"

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

JAR_URL = (
    "https://maven.aliyun.com/repository/central/io/zonky/test/postgres/"
    f"embedded-postgres-binaries-windows-amd64/{PG_VERSION}/"
    f"embedded-postgres-binaries-windows-amd64-{PG_VERSION}.jar"
)


def download_jar(jar_path: Path) -> None:
    print(f"下载 PostgreSQL 二进制包：{JAR_URL}")
    urllib.request.urlretrieve(JAR_URL, jar_path)


def extract_binaries(jar_path: Path, dist_dir: Path) -> Path:
    if (dist_dir / "bin" / "initdb.exe").exists():
        return dist_dir
    temp = dist_dir.parent / f"{dist_dir.name}-tmp"
    temp.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(jar_path) as archive:
        archive.extractall(temp)
    txz = next(temp.rglob("*.txz"))
    with tarfile.open(txz, mode="r:xz") as archive:
        archive.extractall(dist_dir, filter="data")
    shutil.rmtree(temp, ignore_errors=True)
    return dist_dir


def ensure_cluster(bin_dir: Path, data_dir: Path) -> None:
    if (data_dir / "PG_VERSION").exists():
        return
    initdb = bin_dir / "initdb.exe"
    subprocess.run(
        [
            str(initdb),
            "-D",
            str(data_dir),
            "-U",
            "postgres",
            "-A",
            "trust",
            "-E",
            "UTF8",
            "--no-locale",
        ],
        check=True,
    )


def start_server(bin_dir: Path, data_dir: Path, port: int, log_file: Path) -> None:
    import socket

    try:
        with socket.create_connection(("127.0.0.1", port), timeout=1):
            print(f"PostgreSQL 已在端口 {port} 运行")
            return
    except OSError:
        pass
    pg_ctl = bin_dir / "pg_ctl.exe"
    subprocess.run(
        [
            str(pg_ctl),
            "-D",
            str(data_dir),
            "-l",
            str(log_file),
            "-o",
            f"-p {port}",
            "start",
        ],
        check=True,
    )
    for _ in range(20):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1):
                return
        except OSError:
            time.sleep(0.5)
    raise RuntimeError(f"PostgreSQL 未在端口 {port} 上启动")


def create_database(port: int, db_name: str) -> None:
    import psycopg

    conn = psycopg.connect(
        host="127.0.0.1",
        port=port,
        user="postgres",
        dbname="postgres",
        autocommit=True,
    )
    with conn.cursor() as cur:
        cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (db_name,))
        if cur.fetchone() is None:
            cur.execute(f"CREATE DATABASE {db_name} ENCODING 'UTF8'")
            print(f"数据库 {db_name} 已创建")
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=5433)
    parser.add_argument("--db", default="my_legal")
    args = parser.parse_args()

    data_dir = ROOT / "data" / "pgdata"
    dist_dir = ROOT / "data" / "pg-dist" / "pg"
    jar_path = ROOT / "data" / "pg-binaries.jar"
    log_file = ROOT / "data" / "pg.log"

    data_dir.mkdir(parents=True, exist_ok=True)
    if not jar_path.exists() or jar_path.stat().st_size < 10_000_000:
        download_jar(jar_path)
    dist_dir = extract_binaries(jar_path, dist_dir)
    ensure_cluster(dist_dir / "bin", data_dir)
    start_server(dist_dir / "bin", data_dir, args.port, log_file)
    create_database(args.port, args.db)

    url = f"postgresql+psycopg://postgres@127.0.0.1:{args.port}/{args.db}"
    print(f"本地 PostgreSQL 已就绪：{url}")
    print("配置到 .env：MY_LEGAL_DATABASE_URL=" + url)


if __name__ == "__main__":
    main()
