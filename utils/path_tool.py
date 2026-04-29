"""
为项目提供统一绝对路径
"""
import os

def get_project_root()->str:
    """
        获取工程所在的根目录
        :return: 字符串根目录
        """
    # 获取当前文件绝对路径
    current_file=os.path.abspath(__file__)
    # 获取工程的根目录（向上跳两级）
    #G:\Python\Python314\python.exe G:\Python\PycharmProjects\AI_Knowledge_Chat_Work_Assistant\utils\path_tool.py
    #G:\Python\PycharmProjects\AI_Knowledge_Chat_Work_Assistant
    project_root=os.path.dirname(os.path.dirname(current_file))
    return project_root


def get_abs_path(relative_path:str)->str:
    """
    传递相对路径，获得绝对路径
    :param relative_path: 相对路径
    :return: 绝对路径
    """
    #调用get_project_root()函数，得到工程根目录
    project_root=get_project_root()
    #将工程根目录和相对路径拼接成绝对路径
    return os.path.join(project_root,relative_path)

if __name__ == '__main__':
    # print(get_project_root())
    # print(get_abs_path('config/config.yml'))
    print(get_abs_path('logs'))