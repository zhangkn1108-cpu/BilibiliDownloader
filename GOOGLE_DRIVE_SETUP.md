# Google Drive API 设置指南

为了使用Google Drive自动上传功能，您需要设置Google Drive API认证。以下是详细步骤：

## 步骤1：创建Google Cloud项目

1. 访问 [Google Cloud Console](https://console.cloud.google.com/)
2. 点击项目选择器，然后选择"新建项目"
3. 输入项目名称（例如："Bilibili Downloader"）
4. 点击"创建"

## 步骤2：启用Google Drive API

1. 在Google Cloud Console中，确保选择了刚创建的项目
2. 转到"API和服务" > "库"
3. 搜索"Google Drive API"
4. 点击"Google Drive API"
5. 点击"启用"

## 步骤3：创建认证凭据

1. 转到"API和服务" > "凭据"
2. 点击"创建凭据" > "OAuth 2.0 客户端ID"
3. 如果是首次创建，需要配置同意屏幕：
   - 用户类型选择"外部"（如果您不是G Suite用户）
   - 填写应用信息（应用名称、用户支持邮箱、开发者联系信息）
   - 作用域选择：保持默认设置
   - 测试用户：添加您的Google账户
4. 返回"凭据"页面，点击"创建凭据" > "OAuth 2.0 客户端ID"
5. 应用类型选择"桌面应用"
6. 名称可以填写"Bilibili Downloader"
7. 点击"创建"

## 步骤4：下载凭据文件

1. 在创建完成后，会显示客户端ID和密钥
2. 点击"下载JSON"按钮
3. 将下载的JSON文件重命名为 `credentials.json`
4. 将 `credentials.json` 文件放置在项目根目录下（与app.py同级）

## 步骤5：配置重定向URI（如需要）

在某些情况下，您可能需要配置重定向URI：
1. 在"凭据"页面，点击您创建的OAuth 2.0客户端ID
2. 在"已获授权的重定向URI"部分，添加：
   - `http://localhost:5001/api/google-drive-callback`
   - `http://127.0.0.1:5001/api/google-drive-callback`

## 使用说明

1. 确保 `credentials.json` 文件在项目根目录
2. 启动Bilibili下载器应用
3. 在网页界面中，勾选"自动上传到Google云盘"
4. 首次使用时，点击"连接Google云盘"按钮
5. 在弹出的窗口中完成Google账户授权
6. 授权完成后，下载的视频会自动上传到您的Google Drive根目录

## 注意事项

- 首次认证需要通过浏览器完成
- 认证信息会保存在 `token.pickle` 文件中，后续使用无需重复认证
- 如果遇到认证问题，可以删除 `token.pickle` 文件重新认证
- 上传的文件会保存在Google Drive的根目录
- 本地文件在上传后不会自动删除（可在代码中修改此行为）

## 故障排除

### 错误：credentials.json文件未找到
- 确保文件名为 `credentials.json`
- 确保文件位于项目根目录
- 检查文件权限

### 认证失败
- 确保Google Cloud项目中启用了Drive API
- 检查OAuth同意屏幕配置
- 确保测试用户中包含您的Google账户

### 上传失败
- 检查网络连接
- 确认Google Drive有足够存储空间
- 查看控制台错误信息

如有其他问题，请检查控制台输出的错误信息。