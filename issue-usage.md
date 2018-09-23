1. 对个人而言，就如同 TODO list。你可以把所有想要在下一步完成的工作，如 feature 添加、bug 修复等，都写成一个个的 issue ，放在上面。既可以作为提醒，也可以统一管理。

2. 每一次 commit 都可以选择性的与某个 issue 关联。比如在新的commit中添加issue #{num}，就可以与第{num}个issue进行关联。例如：`git commit "msg #{num}"`。这个提交会作为一个 comment ，出现在编号为1的issue记录中。

3. 如使用close，fix等字眼在issue number之前，会自动关闭issue。[link](https://help.github.com/articles/closing-issues-using-keywords/)

4. 对团队而言，这就是一个协作系统。可以用于项目管理。详见[link](http://www.ruanyifeng.com/blog/2017/08/issue.html)