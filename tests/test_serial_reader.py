import queue
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import serial_reader
from serial_reader import SerialReader


class SerialReaderTests(unittest.TestCase):
    def test_wrong_serial_module_emits_actionable_error(self) -> None:
        events = queue.Queue()
        reader = SerialReader(events)

        with patch.object(serial_reader, "serial", SimpleNamespace()):
            reader._read_forever()

        event = events.get_nowait()
        self.assertEqual(event.kind, "disconnected")
        self.assertIn("pyserial", event.message)
        self.assertIn("pip install --upgrade pyserial", event.message)


if __name__ == "__main__":
    unittest.main()
