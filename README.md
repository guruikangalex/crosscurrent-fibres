# CROSSCURRENT 07 · 横风发束实验

**任务 #23771 / 题号 #14758 · Blender 5.3.1 · 原生毛发动力学**

看第 51 帧。橙色圆点表示风场，已经指向画面右侧。浅绿色圆点表示后脑发梢，仍在左侧。继续播放至第 64 帧，就能看到两者转向的时间差。

## 先看成片，再拆解场景

- `Crosscurrent07.mp4` 为 1600 × 900、24 fps、96 帧、4 秒的无声 H.264 视频。每帧均由 Cycles 实际渲染，没有补帧或抽帧保持。
- `Crosscurrent07.blend` 是唯一原生场景。可禁用脚本自动执行打开，默认停在第 51 帧。按空格播放，或直接跳帧。F12 渲染当前画面。实体视图用于看结构，材质及文字对比以 Cycles 渲染为准。
- `renders/` 内三张后视图为 A36 正向吹动、A51 反向输入与余摆、A87 发梢反向。B1 为正面斜视，C38 为发丝细节。A 机位 1920 × 1080，B、C 机位 1920 × 1440。手动切到 B、C 时请关闭 06 集合并改用 4∶3 画幅，渲染脚本会自动处理。
- `EXERCISE.md` 给出单参数练习、量化评分及异常对照。`RIGHTS.md` 说明来源和授权。`evidence/` 保留逐帧测量、汇总与渲染记录。`SHA256SUMS.txt` 覆盖除清单自身之外的全部文件。

## 指示器和计量约定

A 机位固定从后斜方观察，世界 +X 投影到画面左侧。上方标尺读取 `field.strength`，量程为 ±2500。下方标尺读取 15 个后脑发梢的**世界 X 坐标均值**，量程为 ±0.60 BU。两者量纲不同。下方读数未扣无风基线，评分时才与同帧无风结果相减。课堂示范用 Blender 单位 BU，力场数值未经真实风速标定。

场强由关键帧信号乘以 `gain` 得到。参考增益为 1。正向 +850，反向 −2380，反向幅度是正向的 2.8 倍。第 47 帧为零，第 48 帧首次为负。Cloth 的风力影响权重另设为 0.38，上方读数在该权重生效之前取得。改变负向输入或布料风力权重都会改变系统响应，不能当成相同风速下的材料比较。

## 原生结构

| 类别 | 内容 |
|---|---|
| Rig | 无骨架或 IK。使用顶点组约束、原生 Cloth、简单表达式驱动和几何节点绑定 |
| 动画 | 一条线性有符号风场曲线，10 个关键点。相机和人台固定，发束未设位移关键帧 |
| 模拟 | 33 条独立引导带，每条 19 行 × 5 列，共 3,135 顶点、2,376 个四边面。头、颈、肩为三个原生碰撞体。未启用束间自碰撞 |
| GN | 原始 Cloth 结果分成三个分支。内衬保留细分和实体化，发丝分支在两条引导线间插值，标尺分支读取后脑末端均值 |
| 发丝 | 14,850 根动态 Curves，每根 19 个控制点。另有 9,800 根固定冠发。每束首根发丝逐点对应引导带中列，其余发丝在中段平滑相邻排的位移，发根与末梢保留直接绑定 |
| 资源 | 单个原生无损压缩模型，含 96 帧内置 Cloth 点缓存，材质和灯光均为程序化内容，使用内置 Bfont。没有链接库、外部纹理、视频素材或自动执行脚本。输出为相对路径 `//renders/` |

从集合 01 选择 `WIND | gain + signed signal`，在对象自定义属性中编辑 `gain`。改参前选中集合 02 的 `LIVE | Bob ribbon cage`，在物理属性里释放 Cloth 缓存。回到第 1 帧，改参后重新烘焙 1–96 帧并另存。仅改参数、未更新缓存时，指示器和头发可能来自不同的工况。请用 `fresh` 复核。

**边界**　原生求解按束进行。单丝的曲度、束间插值及尖端长短属于造型，未做逐丝碰撞。大幅度改参时可能出现交叠。冠发保持固定，片尾仍有风，视频未做无缝循环。场景保留空的已停用刚体世界以满足动画力场依赖，发束运动由 Cloth 求解。只在 Blender 5.3.1 实测。

## 复验与重建

在解压包根目录打开 PowerShell。若 Blender 未加入搜索路径，请将第一行改为给 `$B` 赋值的 Blender 5.3.1 可执行文件完整路径。输出另存到同级目录。模型重建需要新的文件名。使用 Blender 随附的 NumPy 和 zstandard，无需联网。

```powershell
$B = (Get-Command blender.exe -ErrorAction Stop).Source
$P = (Get-Location).Path
$O = Join-Path (Split-Path $P -Parent) 'CC07_checks'
$A = @('--background','--factory-startup','--disable-autoexec','-t','3')
& $B @A --python-exit-code 1 -P "$P\tools\audit.py"
& $B @A "$P\Crosscurrent07.blend" --python-exit-code 1 -P "$P\tools\verify.py" -- --case fresh --out "$O"
& $B @A --python-exit-code 1 -P "$P\tools\build.py" -- --out "$O\Rebuilt.blend"
& $B @A "$O\Rebuilt.blend" --python-exit-code 1 -P "$P\tools\verify.py" -- --case fresh --out "$O\rebuilt"
```

`audit.py` 校验文件摘要、解压后的模型内容、PNG 元数据、记录中的逐帧数据和评分。`fresh` 从模型读取缓存，再清除缓存并按原参数重算，另行重算 96 帧无风状态。每次在新进程中执行。检查退出码和 `grade.json` 的 `passed` 值。不同平台的浮点结果可能略有差异。

## 重新渲染

以下命令沿用上述变量。默认使用 CPU，可追加 `--device OPTIX` 或 `--device CUDA` 使用支持的设备。交付画面采用 Cycles 的 OptiX 设备和逐帧 OpenImageDenoise。可选的 FFmpeg 7.1 与 libx264 仅用于视频编码和解码。

```powershell
& $B @A "$P\Crosscurrent07.blend" --python-exit-code 1 -P "$P\tools\render.py" -- --out "$O\stills" --width 1920 --samples 88 --frames 'A36,A51,A87,B1,C38' --record "$O\stills.json"
& $B @A "$P\Crosscurrent07.blend" --python-exit-code 1 -P "$P\tools\render.py" -- --out "$O\frames" --width 1600 --samples 36 --frames 'A1-96' --record "$O\sequence.json"
ffmpeg -framerate 24 -start_number 1 -i "$O\frames\CC07_A_%03d.png" -frames:v 96 -an -map_metadata -1 -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:v libx264 -crf 15 -preset slow -movflags +faststart "$O\Crosscurrent07.mp4"
ffmpeg -v error -xerror -i "$P\Crosscurrent07.mp4" -map 0:v:0 -f framehash "$O\decoded.sha256"
```

`evidence/sequence.json` 和 `stills.json` 记录每帧实渲前的引导网格与发丝坐标 SHA-256，以及该帧图像的 SHA-256。视频源 PNG 可重渲，包内只保留逐帧记录。交付视频逐帧解码结果见 `decoded.sha256`。原始渲染帧转为相同的 BT.709、YUV 4∶2∶0 后与视频对齐，96 帧 SSIM 平均为 0.99624，最小为 0.99577。该指标只反映编码前后的图像相似度，物理正确性单独验收。

