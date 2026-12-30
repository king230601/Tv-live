# Tv-live

一个轻量的 M3U/M3U8 播放列表检查工具：解析直播源列表，并发检测每个频道链接是否还能打开，并可以导出一份只保留可用频道的干净列表。

只使用 Python 标准库，无需安装任何依赖，Python 3.9+ 即可运行。

## 用法

检查本地播放列表：

```bash
python3 tv_live.py playlist.m3u
```

检查在线播放列表：

```bash
python3 tv_live.py https://example.com/playlist.m3u --timeout 5
```

导出只包含可用频道的列表：

```bash
python3 tv_live.py playlist.m3u --output working.m3u --workers 20
```

## 参数

| 参数 | 说明 | 默认值 |
| --- | --- | --- |
| `source` | 播放列表文件路径或 http(s) 链接 | 必填 |
| `--timeout` | 单个频道检测超时（秒） | 5 |
| `--workers` | 并发检测数量 | 10 |
| `--output` | 导出可用频道列表到该文件 | 不导出 |
| `--quiet` | 只显示汇总，不逐条打印 | 关闭 |

## 输出示例

```text
OK   [新闻] 示例新闻台 (312ms)
FAIL [体育] 示例体育台 (HTTP 404)

1/2 channels working.
Wrote 1 working channels to working.m3u
```

## 说明

- 检测方式为带 `Range` 头的轻量 GET 请求，只读取少量数据，不会完整拉流。
- 本工具只检查链接可达性，不提供、不抓取任何直播源内容；请只检测你有权使用的播放列表。
- 示例列表见 [`examples/sample.m3u`](examples/sample.m3u)（其中的链接为占位示例）。

## 测试

```bash
python3 -m unittest discover -s tests
```

## License

MIT
