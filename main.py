from auto import authenticate
from scroll import ScrollBlock
import time


def main():
    # Выполняем авторизацию
    print("Начинаем авторизацию...")
    driver = authenticate()

    if driver:
        try:
            # Инициализируем объект для прокрутки
            scroll_handler = ScrollBlock(driver)

            # Ждем полной загрузки страницы после авторизации
            time.sleep(5)

            # Начинаем прокрутку
            print("Начинаем прокрутку блока...")
            scroll_handler.start_scrolling()

        except Exception as e:
            print(f"Произошла ошибка: {e}")
            driver.quit()
    else:
        print("Не удалось выполнить авторизацию!")


if __name__ == "__main__":
    main()
