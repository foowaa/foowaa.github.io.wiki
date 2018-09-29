reset, checkout, revert是git上代码回滚的三个命令。

一个需要理解的是：工作区，缓存区和版本库。

`git reset --hard HEAD/HEAD^/HEAD^^/HEAD~3/{ID}`

全部回滚。

`git checkout HEAD/HEAD^/HEAD^^/HEAD~3/{ID}`

用于查看过去的某个版本

`git revert HEAD/HEAD^/HEAD^^/HEAD~3/{ID}`

不改变提交历史，作用类似于reset。

`git checkout -- {file}`

舍弃缓存区修改。

`git checkout HEAD/HEAD^/HEAD^^/HEAD~3/{ID} {file} `

用于查看某个文件过去的某个版本。

