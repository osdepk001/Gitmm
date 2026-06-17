"""平台抽象层（Gitee + GitHub）。

通过 PlatformClient 抽象基类统一两平台 API，UI 层只跟抽象接口打交道。
新增平台只需：1) 继承 PlatformClient；2) 在 registry 注册；3) detector 加正则。
"""
