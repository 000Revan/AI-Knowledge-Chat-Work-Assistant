"""
config文件处理
"""

import yaml
from dotenv import load_dotenv
from utils.path_tool import get_abs_path

load_dotenv()

#加载项目配置文件
def load_config(config_path:str=get_abs_path("config/config.yml"),encoding:str="utf-8"):
    """
    加载config.yml配置文件
    :param config_path:配置文件路径
    :param encoding: 编码：utf-8
    :return: 配置文件
    """
    with open(config_path,"r",encoding=encoding) as f:
        return yaml.load(f,Loader=yaml.FullLoader)  #加载配置文件


config=load_config()

if __name__ == '__main__':
    print(config["chat_model_name"])