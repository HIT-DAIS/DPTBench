# coding=utf-8
"""
Author: sunxy
Email: sunxy19@act.buaa.edu.cn
Data: 2020/10/24 9:04 下午
"""
def saveSynDB(filename, content:list):
    count = 0
    with open(filename, 'w') as f:
        for line in content:
            f.write("#{}:\n".format(count))
            loc_list = []
            for p in line:
                loc_str = "{},{}".format(p[0], p[1])
                loc_list.append(loc_str)
            f.write(">0:{};\n".format(';'.join(loc_list)))
            count += 1
    return

