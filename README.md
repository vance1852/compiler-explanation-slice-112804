# 场馆建议试跑的程序切片与可移交反例

examples/source.txt 是场地方提交的演练源码。examples/scenario.json 保存合成场景、设备回执及交接记录。引用均指本地虚构地点和对象。

## 资料约定

演练名称和观测探针为本地合同。赋值给 meetup 更改引用同一集结点对象，times 记录模拟器实际观察的动作先后。模型 map1 声明允许的输入字段和到达延时上限。prior 表示已经存在并关联合同版本的复核材料。

## 检查交接

使用 Python 3.11 或更新版本，依赖为标准库。根目录执行 `python3 -m unittest -v` 检查输入及字节指纹。运行 `python3 bundle.py` 查看资料清单和源行数，运行 `python3 bundle.py --source` 查看原文。可以传入同结构的目录。manifest.json 保存源码与场景的字节指纹。
