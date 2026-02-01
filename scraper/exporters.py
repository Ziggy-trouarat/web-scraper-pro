"""Data export utilities for CSV and JSON formats."""

import csv
import json
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Optional, TextIO
from datetime import datetime


class Exporter(ABC):
    """Base class for data exporters."""

    def __init__(self, filepath: str | Path):
        """
        Initialize the exporter.

        Args:
            filepath: Path to the output file.
        """
        self.filepath = Path(filepath)
        self._file: Optional[TextIO] = None
        self._count = 0

    @abstractmethod
    def write_row(self, data: dict[str, Any]) -> None:
        """Write a single row of data."""
        pass

    @abstractmethod
    def write_rows(self, data: list[dict[str, Any]]) -> None:
        """Write multiple rows of data."""
        pass

    def open(self) -> "Exporter":
        """Open the file for writing."""
        self.filepath.parent.mkdir(parents=True, exist_ok=True)
        self._file = open(self.filepath, "w", newline="", encoding="utf-8")
        return self

    def close(self) -> None:
        """Close the file."""
        if self._file:
            self._file.close()
            self._file = None

    def __enter__(self) -> "Exporter":
        return self.open()

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.close()

    @property
    def count(self) -> int:
        """Get the number of rows written."""
        return self._count


class CSVExporter(Exporter):
    """Export data to CSV format."""

    def __init__(
        self,
        filepath: str | Path,
        fieldnames: Optional[list[str]] = None,
        delimiter: str = ",",
        include_header: bool = True,
    ):
        """
        Initialize the CSV exporter.

        Args:
            filepath: Path to the output file.
            fieldnames: List of field names. If None, inferred from first row.
            delimiter: CSV delimiter character.
            include_header: Whether to write a header row.
        """
        super().__init__(filepath)
        self.fieldnames = fieldnames
        self.delimiter = delimiter
        self.include_header = include_header
        self._writer: Optional[csv.DictWriter] = None

    def _ensure_writer(self, data: dict[str, Any]) -> None:
        """Ensure the CSV writer is initialized."""
        if self._writer is None:
            if self.fieldnames is None:
                self.fieldnames = list(data.keys())
            self._writer = csv.DictWriter(
                self._file,
                fieldnames=self.fieldnames,
                delimiter=self.delimiter,
                extrasaction="ignore",
            )
            if self.include_header:
                self._writer.writeheader()

    def write_row(self, data: dict[str, Any]) -> None:
        """Write a single row to the CSV file."""
        if self._file is None:
            raise RuntimeError("Exporter not opened. Use 'with' statement or call open().")
        self._ensure_writer(data)
        self._writer.writerow(data)
        self._count += 1

    def write_rows(self, data: list[dict[str, Any]]) -> None:
        """Write multiple rows to the CSV file."""
        for row in data:
            self.write_row(row)


class JSONExporter(Exporter):
    """Export data to JSON format."""

    def __init__(
        self,
        filepath: str | Path,
        pretty: bool = True,
        as_array: bool = True,
        include_metadata: bool = False,
    ):
        """
        Initialize the JSON exporter.

        Args:
            filepath: Path to the output file.
            pretty: Whether to format the JSON with indentation.
            as_array: If True, output as array. If False, outputs JSON Lines.
            include_metadata: Whether to include scraping metadata.
        """
        super().__init__(filepath)
        self.pretty = pretty
        self.as_array = as_array
        self.include_metadata = include_metadata
        self._data: list[dict[str, Any]] = []

    def write_row(self, data: dict[str, Any]) -> None:
        """Write a single row of data."""
        if self._file is None:
            raise RuntimeError("Exporter not opened. Use 'with' statement or call open().")

        if self.as_array:
            self._data.append(data)
        else:
            self._file.write(json.dumps(data) + "\n")
        self._count += 1

    def write_rows(self, data: list[dict[str, Any]]) -> None:
        """Write multiple rows of data."""
        for row in data:
            self.write_row(row)

    def close(self) -> None:
        """Close the file and finalize JSON output."""
        if self._file and self.as_array:
            output: dict[str, Any] | list[dict[str, Any]]
            if self.include_metadata:
                output = {
                    "metadata": {
                        "exported_at": datetime.now().isoformat(),
                        "total_records": len(self._data),
                    },
                    "data": self._data,
                }
            else:
                output = self._data

            if self.pretty:
                json.dump(output, self._file, indent=2, ensure_ascii=False)
            else:
                json.dump(output, self._file, ensure_ascii=False)

        super().close()
        self._data = []


def export_to_csv(
    data: list[dict[str, Any]],
    filepath: str | Path,
    **kwargs: Any,
) -> int:
    """
    Convenience function to export data to CSV.

    Args:
        data: List of dictionaries to export.
        filepath: Output file path.
        **kwargs: Additional arguments for CSVExporter.

    Returns:
        Number of rows written.
    """
    with CSVExporter(filepath, **kwargs) as exporter:
        exporter.write_rows(data)
        return exporter.count


def export_to_json(
    data: list[dict[str, Any]],
    filepath: str | Path,
    **kwargs: Any,
) -> int:
    """
    Convenience function to export data to JSON.

    Args:
        data: List of dictionaries to export.
        filepath: Output file path.
        **kwargs: Additional arguments for JSONExporter.

    Returns:
        Number of rows written.
    """
    with JSONExporter(filepath, **kwargs) as exporter:
        exporter.write_rows(data)
        return exporter.count
