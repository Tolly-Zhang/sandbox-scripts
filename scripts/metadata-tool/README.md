# Metadata Tool


[![Download ZIP](https://img.shields.io/badge/Download-ZIP-blue?style=for-the-badge&logo=github)](https://download-directory.github.io/?url=https://github.com/Tolly-Zhang/sandbox/tree/main/scripts/metadata-tool)


This script batch-overrides date/time metadata on image and video files using ExifTool. It reads the target date from each file's filename prefix and writes it back into the file's EXIF/QuickTime metadata fields. Configuration is driven entirely by `config.json`, so file locations, date formats, and behavior can be adjusted without editing the script.


## Prerequisites
- Windows 10/11
- Python 3.9 or newer


### Dependencies
The script expects the tool location in `config.json` (or available on PATH/in the script folder).
| Dependency | Use                                      |
| :--------- | :--------------------------------------- |
| `ExifTool` | Reading and writing image/video metadata |


## Setup
1. Install ExifTool and place it in the script's folder, or note its install path for `config.json`.
   - ExifTool:
        ```powershell
        winget install -e --id OliverBetz.ExifTool
        ```
2. Update `exiftool_path` in `config.json` if ExifTool is not in the script folder or on `PATH`.


3. Place the files you want to process in the `files` folder next to the script (or update `target_folder` in `config.json`). Filenames must start with a date prefix (e.g. `2026-07-09 ...`), using the separator set in `date_separator`.


4. Test by running:
    ```powershell
    python metadata_tool.py
    ```
   Set `"dry_run": true` in `config.json` first to preview the ExifTool commands without modifying any files.


## Configuration


| Parameter                      | Type           | Usage                                                                                            |
| :----------------------------- | :------------- | :----------------------------------------------------------------------------------------------- |
| `target_folder`                | `string`       | Folder (relative to the script) containing files to process. Defaults to `files`.                |
| `date_separator`               | `string`       | Character separating year, month, and day in the filename prefix (e.g. `-`, `/`).                |
| `time_value`                   | `string`       | Time value written to metadata alongside the parsed date, in `HH:MM:SS` format.                  |
| `date_prefix_length`           | `int`          | Number of leading characters in the filename that make up the date (e.g. `10` for `YYYY-MM-DD`). |
| `dry_run`                      | `bool`         | If `true`, prints the ExifTool commands instead of running them.                                 |
| `recursive`                    | `bool`         | If `true`, processes files in subfolders of `target_folder` as well.                             |
| `image_extensions`             | `list<string>` | File extensions treated as images (case-insensitive).                                            |
| `video_extensions`             | `list<string>` | File extensions treated as videos (case-insensitive).                                            |
| `skip_invalid_day`             | `bool`         | If `true`, stops processing a file whose day value matches `invalid_day_values`.                 |
| `invalid_day_values`           | `list<string>` | Day values considered invalid (e.g. `["00"]`).                                                   |
| `overwrite_original`           | `bool`         | Whether ExifTool should overwrite the original file instead of keeping a `_original` backup.     |
| `use_local_timezone_for_video` | `bool`         | If `true`, applies the machine's local timezone offset to video timestamps.                      |
| `manual_timezone_offset`       | `string/null`  | Fixed timezone offset (e.g. `"-07:00"`) to use for videos instead of the local timezone.         |
| `exiftool_path`                | `string/null`  | Path to the ExifTool executable. If omitted, ExifTool must be in the script folder or on `PATH`. |
| `extra_exiftool_args`          | `list<string>` | Additional raw arguments appended to every ExifTool command.                                     |
| `log_file`                     | `string/null`  | Reserved for future logging support.                                                             |
| `exclude_patterns`             | `list<string>` | Glob patterns for files to skip (e.g. `["*.tmp"]`).                                              |
| `encoding`                     | `string`       | Charset ExifTool uses for filenames (e.g. `UTF8`).                                               |


## Usage
Run the script from the command line:
```powershell
python metadata_tool.py
```

All behavior is controlled through `config.json` in the same folder as the script. No command-line arguments are needed.