# GitHub 发布步骤

仓库可见性：**Public**（已确认）。本地未安装 Git / gh CLI，GitHub 连接器当前未挂载，
可从下面两种方式任选其一完成发布。

## 方式 A：网页上传（无需装 Git，最快）

1. 打开 https://github.com/new ；
2. 填写仓库名，建议：`cdn-origin-lab`（或 `cdn-origin-recon-lab`）；
3. Description 填：`授权自建的 CDN 源站定位教学实验环境（历史 DNS / 子域名 / 响应头 / 邮件头旁路）`；
4. 选择 **Public**，不要勾选 "Add a README file"（本项目已自带 README）；
5. 创建后点击 **uploading an existing file**，把 `cdn-lab.zip` 解压后的全部文件拖入
   （保持 `origin/`、`edge/`、`data/` 目录结构）；
6. 提交 commit：`Initial commit: CDN origin recon lab`，等待上传完成。

## 方式 B：安装 Git 后命令行推送

1. 安装 Git（https://git-scm.com/download/win），完成后重开终端；
2. 在本目录执行：

```powershell
cd C:\Users\LEN\Doubao\chats\2026-11-28\new-chat\cdn-lab
git init
git add .
git commit -m "Initial commit: CDN origin recon lab"
git branch -M main
git remote add origin https://github.com/<你的用户名>/<仓库名>.git
git push -u origin main
```

3. 首次推送会弹出登录窗口，或要求输入 Personal Access Token（Settings → Developer settings → Tokens，勾选 `repo` 权限）。

## 仓库元信息建议

- **Topics**：`cdn` `reconnaissance` `security-lab` `dns` `origin-server` `educational`
- **License**：MIT（仓库根目录已带 LICENSE）
- **README 顶部**：已含项目简介、快速开始、目录与合规声明

## 发布前自检

- [ ] 仓库为 Public（如后续改私有，在 Settings → General → Danger Zone 调整）
- [ ] `origin/ edge/ data/` 目录结构完整
- [ ] LICENSE、.gitignore、README.md 已上传
- [ ] 不含任何真实域名、真实 IP、凭据或攻击载荷
- [ ] `self_check.py` 在本地可 9/9 通过
