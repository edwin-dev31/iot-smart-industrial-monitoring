from database import InfluxClient
from mqtt import MqttSubscriber


def main():
    db = InfluxClient()
    subscriber = MqttSubscriber(db)
    subscriber.start()


if __name__ == "__main__":
    main()
