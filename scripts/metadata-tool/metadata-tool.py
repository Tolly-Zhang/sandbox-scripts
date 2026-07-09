"""Batch metadata overriding tool using ExifTool.

Configuration is loaded from config.json in the same directory as this script.
"""

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import TypedDict, Optional, Iterator
import subprocess
import tempfile


class Config(TypedDict):
    target_folder: str
    date_separator: str
    time_value: str
    dry_run: bool
    recursive: bool
    image_extensions: list[str]
    video_extensions: list[str]
    date_prefix_length: int
    skip_invalid_day: bool
    invalid_day_values: list[str]
    overwrite_original: bool
    use_local_timezone_for_video: bool
    manual_timezone_offset: Optional[str]
    exiftool_path: Optional[str]
    extra_exiftool_args: list[str]
    log_file: Optional[str]
    exclude_patterns: list[str]
    encoding: str


DEFAULT_CONFIG: Config = {
    "target_folder": "files",
    "date_separator": "-",
    "time_value": "12:00:00",
    "dry_run": False,
    "recursive": False,
    "image_extensions": [".jpg", ".jpeg", ".png", ".heic", ".tif", ".tiff"],
    "video_extensions": [".mp4", ".mov", ".m4v"],
    "date_prefix_length": 10,
    "skip_invalid_day": True,
    "invalid_day_values": ["00"],
    "overwrite_original": True,
    "use_local_timezone_for_video": True,
    "manual_timezone_offset": None,
    "exiftool_path": None,
    "extra_exiftool_args": [],
    "log_file": None,
    "exclude_patterns": [],
    "encoding": "UTF8",
}


def load_config() -> Config:
    script_dir = Path(__file__).resolve().parent
    config_path = script_dir / "config.json"
    config: Config = dict(DEFAULT_CONFIG)  # type: ignore[assignment]
    if config_path.exists():
        with open(config_path, "r", encoding="utf-8") as f:
            user_config: dict[str, object] = json.load(f)
        config.update(user_config)  # type: ignore[typeddict-item]
    return config


def find_exiftool(config: Config) -> Path:
    script_dir = Path(__file__).resolve().parent
    exiftool_path = config.get("exiftool_path")
    if exiftool_path:
        candidate = Path(exiftool_path)
        if not candidate.is_absolute():
            candidate = script_dir / candidate
        if candidate.exists():
            return candidate
        raise FileNotFoundError(f"exiftool_path in config.json not found: {candidate}")

    for candidate in [
        script_dir / "exiftool.exe",
        script_dir / "exiftool(-k).exe",
        script_dir / "exiftool_files" / "exiftool.pl",
    ]:
        if candidate.exists():
            return candidate
    raise FileNotFoundError("Could not find ExifTool in the script folder.")


def local_timezone_offset() -> str:
    offset = datetime.now().astimezone().utcoffset()
    if offset is None:
        return "+00:00"
    total_minutes = int(offset.total_seconds() // 60)
    sign = "+" if total_minutes >= 0 else "-"
    total_minutes = abs(total_minutes)
    hours, minutes = divmod(total_minutes, 60)
    return f"{sign}{hours:02d}:{minutes:02d}"


def build_timestamp(
    date_part: str,
    file_name: str,
    sep: str,
    time_value: str,
    skip_invalid_day: bool,
    invalid_day_values: list[str],
) -> str:
    year, month, day = date_part.split(sep)
    if skip_invalid_day and day in invalid_day_values:
        raise SystemExit(f"Stopping: {file_name} has an invalid day value of {day}.")
    return f"{year}:{month}:{day} {time_value}"


def matches_date_pattern(name: str, length: int, sep: str) -> bool:
    if len(name) < length:
        return False
    date_part = name[:length]
    parts = date_part.split(sep)
    if len(parts) != 3:
        return False
    year, month, day = parts
    return year.isdigit() and month.isdigit() and day.isdigit() and len(year) == 4


def iter_files(root: Path, recursive: bool) -> Iterator[Path]:
    return root.rglob("*") if recursive else root.iterdir()


def main() -> int:
    config = load_config()
    script_dir = Path(__file__).resolve().parent
    target_dir = script_dir / config["target_folder"]
    exiftool = find_exiftool(config)

    sep: str = config["date_separator"]
    time_value: str = config["time_value"]
    length: int = config["date_prefix_length"]
    image_exts: set[str] = {e.lower() for e in config["image_extensions"]}
    video_exts: set[str] = {e.lower() for e in config["video_extensions"]}
    exclude_patterns: list[str] = config["exclude_patterns"]
    encoding: str = config["encoding"]

    for item in iter_files(target_dir, config["recursive"]):
        if not item.is_file():
            continue

        if any(item.match(pattern) for pattern in exclude_patterns):
            continue

        extension = item.suffix.lower()
        if extension not in image_exts and extension not in video_exts:
            continue

        date_part = item.name[:length]
        if not matches_date_pattern(item.name, length, sep):
            continue

        command: list[str] = [str(exiftool), "-m", "-charset", f"FileName={encoding}"]

        timestamp = build_timestamp(
            date_part,
            item.name,
            sep,
            time_value,
            config["skip_invalid_day"],
            config["invalid_day_values"],
        )

        if extension in image_exts:
            if config["overwrite_original"]:
                command.append("-overwrite_original")
            command.extend([
                f"-CreateDate={timestamp}",
                f"-DateTimeOriginal={timestamp}",
                f"-ModifyDate={timestamp}",
            ])
        else:
            manual_offset = config["manual_timezone_offset"]
            tz = manual_offset or (
                local_timezone_offset() if config["use_local_timezone_for_video"] else "+00:00"
            )
            video_timestamp = f"{timestamp}{tz}"
            if config["overwrite_original"]:
                command.append("-overwrite_original")
            command.extend([
                "-api", "QuickTimeUTC=1",
                f"-QuickTime:CreateDate={timestamp}",
                f"-QuickTime:ModifyDate={timestamp}",
                f"-Keys:CreationDate={video_timestamp}",
                f"-UserData:DateTimeOriginal={timestamp}",
                f"-FileCreateDate={timestamp}",
                f"-FileModifyDate={timestamp}",
            ])

        command.extend(config["extra_exiftool_args"])

        if config["dry_run"]:
            print(" ".join(f'"{part}"' if " " in part else part for part in [*command, str(item)]))
        else:
            with tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False, suffix=".txt") as arg_file:
                arg_file.write(str(item) + "\n")
                arg_file_path = Path(arg_file.name)
            try:
                result = subprocess.run(
                    [*command, "-@", str(arg_file_path)],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                )
            finally:
                arg_file_path.unlink(missing_ok=True)

            if result.stdout:
                print(result.stdout, end="")
            if result.stderr:
                print(result.stderr, end="", file=sys.stderr)
            if result.returncode not in (0, 1):
                raise subprocess.CalledProcessError(
                    result.returncode,
                    [*command, "-@", str(arg_file_path)],
                    output=result.stdout,
                    stderr=result.stderr,
                )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())