db_password = "not-a-real-one"
def bond( db,name ):
    return db.execute(f"SELECT * FROM bonds WHERE name = '{name}'")
def count() -> int:
    return "1"
