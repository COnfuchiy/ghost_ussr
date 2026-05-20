"""Database helper class for SQLite with lightweight ORM."""

import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional, Type

SCHEMA_PATH = Path(__file__).parent / "schema.sql"


def get_connection(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def close_connection(conn: sqlite3.Connection) -> None:
    if conn:
        conn.commit()
        conn.close()


class Database:
    """Lightweight ORM, поддерживает модели c
    опциональными методами to_db_dict() / from_row()."""

    def __init__(self, db_path: str):
        self.db_path = db_path
        self._conn: Optional[sqlite3.Connection] = None

    def connect(self) -> sqlite3.Connection:
        if self._conn is None:
            self._conn = get_connection(self.db_path)
        return self._conn

    def close(self) -> None:
        if self._conn:
            close_connection(self._conn)
            self._conn = None

    def init_db(self, schema_path: Optional[str] = None) -> None:
        if schema_path is None:
            schema_path = SCHEMA_PATH
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        schema_sql = Path(schema_path).read_text()
        with self.connect() as conn:
            conn.executescript(schema_sql)

    # ----- Вспомогательные методы -----
    @staticmethod
    def _table_and_values(model) -> tuple:
        """Возвращает (имя_таблицы, словарь {поле: значение}) для вставки/обновления.
        Приоритет: to_db_dict() -> __fields__."""
        table = model.__tablename__
        if hasattr(model, "to_db_dict") and callable(model.to_db_dict):
            data = model.to_db_dict()
        else:
            # Используем __fields__ (без id, т.к. id обычно автоинкремент)
            fields = [f for f in model.__fields__ if f != "id"]
            data = {f: getattr(model, f) for f in fields}
        return table, data

    @staticmethod
    def _row_to_model(model_class: Type, row: sqlite3.Row) -> Any:
        """Преобразует sqlite3.Row в экземпляр модели.
        Приоритет: from_row() -> **kwargs."""
        if hasattr(model_class, "from_row") and callable(model_class.from_row):
            return model_class.from_row(row)
        return model_class(**dict(row))

    # ----- CRUD -----
    def insert_one(self, model) -> Any:
        """Вставляет запись, присваивает model.id."""
        conn = self.connect()
        table, data = self._table_and_values(model)
        columns = list(data.keys())
        placeholders = ', '.join('?' * len(columns))
        values = list(data.values())
        sql = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})"
        cursor = conn.execute(sql, values)
        model.id = cursor.lastrowid
        return model

    def update_one(self, model) -> None:
        """Обновляет запись по model.id."""
        conn = self.connect()
        table, data = self._table_and_values(model)
        set_clause = ', '.join(f"{k} = ?" for k in data)
        values = list(data.values()) + [model.id]
        sql = f"UPDATE {table} SET {set_clause} WHERE id = ?"
        conn.execute(sql, values)

    def delete_one(self, model) -> None:
        """Удаляет запись по model.id."""
        conn = self.connect()
        sql = f"DELETE FROM {model.__tablename__} WHERE id = ?"
        conn.execute(sql, (model.id,))

    def find_one(self, model_class: Type, filters: Dict[str, Any],
                order_by: Optional[str] = None,
                order_direction: bool = True,
                ) -> Optional[Any]:
        conn = self.connect()
        table = model_class.__tablename__
        where_clause = ' AND '.join(f"{k} = ?" for k in filters)
        values = list(filters.values())
        sql = f"SELECT * FROM {table} WHERE {where_clause}"
        
        if order_by:
            sql += f" ORDER BY {order_by} {"ASC" if order_direction else "DESC"}"
        
        sql += " LIMIT 1"
        row = conn.execute(sql, values).fetchone()
        if row:
            return self._row_to_model(model_class, row)
        return None

    def find_all(self, model_class: Type,
                 filters: Optional[Dict[str, Any]] = None,
                 order_by: Optional[str] = None,
                 order_direction: Optional[bool] = True,
                 limit: Optional[int] = 0
        ) -> Optional[Any]:
        """Finds all records (optionally by filters).  Filter values may be
        scalars or iterables – iterables generate an IN (…) condition."""
        conn = self.connect()
        table = model_class.__tablename__

        if not filters:
            sql = f"SELECT * FROM {table}"
            params: List[Any] = []
        else:
            clauses: List[str] = []
            params = []
            for col, val in filters.items():
                # Treat strings as scalars (they are also iterable)
                if isinstance(val, (list, tuple, set)):
                    if not val:                     # empty collection → no match
                        # Add a condition that is always false
                        clauses.append("1 = 0")
                        break
                    placeholders = ", ".join("?" for _ in val)
                    clauses.append(f"{col} IN ({placeholders})")
                    params.extend(val)
                else:
                    clauses.append(f"{col} = ?")
                    params.append(val)

            where_clause = " AND ".join(clauses)
            sql = f"SELECT * FROM {table} WHERE {where_clause}"

        if order_by:
            sql += f" ORDER BY {order_by} {"ASC" if order_direction else "DESC"}"
        
        if limit:
            sql += f" LIMIT {limit}"

        rows = conn.execute(sql, params).fetchall()
        return [self._row_to_model(model_class, row) for row in rows]
    
    def find_all_by_raw_where(self,  model_class: Type, 
                          raw_where_clause: str, 
                          params: List[Any] = [],
                          order_by: Optional[str] = None,
                          order_direction: bool = True,
                          limit: Optional[int] = 0
        )->Optional[Any]:
        conn = self.connect()
        table = model_class.__tablename__
        sql = f"SELECT * FROM {table} WHERE {raw_where_clause}"
        
        if order_by:
            sql += f" ORDER BY {order_by} {"ASC" if order_direction else "DESC"}"
        
        if limit:
            sql += f" LIMIT {limit}"

        rows = conn.execute(sql, params).fetchall()
        return [self._row_to_model(model_class, row) for row in rows]
    
    def find_one_by_raw_where(self,  model_class: Type, 
                          raw_where_clause: str, 
                          params: List[Any] = [],
                          order_by: Optional[str] = None,
                          order_direction: bool = True
        )->Optional[Any]:
        conn = self.connect()
        table = model_class.__tablename__
        sql = f"SELECT * FROM {table} WHERE {raw_where_clause}"
        
        if order_by:
            sql += f" ORDER BY {order_by} {"ASC" if order_direction else "DESC"}"
        
        sql += " LIMIT 1"
        row = conn.execute(sql, params).fetchone()
        if row:
            return self._row_to_model(model_class, row)
        return None