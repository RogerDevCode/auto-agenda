import unittest
import sys
import os
from unittest.mock import MagicMock, patch

# --- Mockear dependencias ANTES de importar ---
sys.modules['pg8000'] = MagicMock()
sys.modules['pg8000.dbapi'] = MagicMock()
sys.modules['dotenv'] = MagicMock()

# Mock variable entorno
os.environ['DB_DSN'] = 'postgres://u:p@localhost:5432/db'

import main

class TestKeepAlive(unittest.TestCase):

    def setUp(self):
        # Config Dummy
        main.config = MagicMock()
        main.config.__getitem__.side_effect = lambda x: {
            'SETTINGS': {'min_daily_requests': '10', 'max_daily_requests': '200'},
            'LOGGING': {'file_path': 'test.log', 'level': 'INFO', 'format': '%(message)s', 'date_format': ''}
        }.get(x, {})
        main.logger = MagicMock()

    def test_sleep_logic(self):
        """Valida matematicas de intervalos"""
        sleep = main.get_sleep_time()
        self.assertTrue(300 < sleep < 11000)

    def test_db_connection(self):
        """Valida flujo de conexion con pg8000"""
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        
        main.pg8000.dbapi.connect.return_value = mock_conn
        mock_conn.cursor.return_value = mock_cursor
        
        main.access_db()
        
        main.pg8000.dbapi.connect.assert_called_once()
        mock_cursor.execute.assert_called_with("SELECT 1;")
        mock_conn.close.assert_called()

if __name__ == '__main__':
    unittest.main()
