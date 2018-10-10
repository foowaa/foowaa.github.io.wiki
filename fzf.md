### 安装：
```shell
brew install fzf

# To install useful key bindings and fuzzy completion:
$(brew --prefix)/opt/fzf/install
```

### 用法1：

`命令 | fzf `

会将命令的输出管道导入fzf，进行筛选。

### 用法2：

`vim ../**<TAB>`

自动产生可能，进行查找

### 用法3:

```
Ctrl-T 快速选择当前目录文件，并把文件名打印出来
Ctrl-R 使用fzf来过滤history命令
ALT-C 进入选中的目录
```

其中iterm默认option键为normal模式，需要设置为Esc+模式。

