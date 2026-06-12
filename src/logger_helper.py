import logging

def add_temp_file_handler(filename, level=logging.DEBUG):
    formatter = logging.Formatter(
        "%(asctime)s - %(levelname)s - %(name)s - %(message)s"
    )
    handler = logging.FileHandler(filename)
    handler.setLevel(level)
    handler.setFormatter(formatter)

    root = logging.getLogger()
    root.addHandler(handler)

    return handler


def remove_temp_file_handler(handler):
    root = logging.getLogger()
    root.removeHandler(handler)
    handler.close()
