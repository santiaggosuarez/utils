import time
from selenium import webdriver

URL = "https://www.google.com"
ESPERA_INICIAL = 180
INTERVALO_RECARGA = 2

def main():
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")

    with webdriver.Chrome(options=options) as driver:
        driver.get(URL)
        time.sleep(ESPERA_INICIAL)

        while True:
            driver.refresh()
            time.sleep(INTERVALO_RECARGA)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nRecarga detenida.")
