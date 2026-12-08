from clickhouse_driver import Client

clickhouse_client = Client(
    host='localhost',
    port=9000,
    database='ml_analytics',
    user='default',
    password=''
)


def check_connection():
    """Проверяет подключение к ClickHouse."""
    try:
        result = clickhouse_client.execute('SELECT 1')
        return result[0][0] == 1
    except Exception as error:
        print(f'Ошибка подключения к ClickHouse: {error}')
        return False