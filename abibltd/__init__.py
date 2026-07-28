# Use PyMySQL as MySQLdb on shared hosting (Afrinnovator / cPanel).
try:
    import pymysql

    pymysql.install_as_MySQLdb()
except ImportError:
    pass
