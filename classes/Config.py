import configparser

class Config:
    def __init__(self):
        self.config = configparser.ConfigParser()
        self.config.read('classes/conf.conf')

    def get_key(self, bucket: str, id: str):
        return self.config.get(bucket, id)