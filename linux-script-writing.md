理论上讲，只要一门语言提供了解释器（而不仅是编译器），这门语言就可以胜任脚本编程，常见的解释型语言都是可以用作脚本编程的，如：Perl、Tcl、Python、PHP、Ruby。Perl是最老牌的脚本编程语言了，Python这些年也成了一些linux发行版的预置解释器。

编译型语言，只要有解释器，也可以用作脚本编程，如C shell是内置的（/bin/csh），Java有第三方解释器Jshell。

如下是一个Python Shell Script示例（假设文件名叫test.py）：

```python
#!/opt/anaconda3/bin/python
if __name__=="__main__":
  print("hello world")
```
执行：

`/opt/anaconda3/bin/python test.py`

或者：

```shell
chmod +x test.py
./test.py
```