# 贵高校园 3D 实景建模与漫游协同仓库

本仓库采用 **「单栋独立 `.blend` 模块 + 总装 `Link` 组装 + GitHub 分支 PR 审核」** 模式，全校每一栋建筑均已独立拆分，改造型、改材质颜色均互不连带、零冲突。

---

## 一、目录结构说明

```text
guigao-campus/
├── modeling/                        # 【建模主战场】
│   ├── campus_master.blend          # 总装文件（Link 全校 28 个模块，仅由总负责人维护与导出）
│   ├── textures/                    # 全校公共贴图（所有模块通过相对路径共享）
│   ├── modules/                     # 28 个独立建筑/区域子模块（每人只改自己负责的 .blend）
│   ├── export_campus_glb.py         # 从总装导出漫游模型的脚本
│   └── 一键导出漫游GLB.cmd           # 双击即可生成最新 模型/campus.glb
├── 建模源码/                         # 自动化建模 Python 脚本
├── app/                             # 网页漫游交互代码（含 NBA 2K 街头篮球系统）、外景与 8 套角色模型
├── vendor/                          # 前端第三方库
├── 模型/                            # campus.glb.gz（~35.8MB无损压缩，克隆即玩）、campus.json、dorm-w31.glb（590间宿舍）
├── 联机网页版/                       # Cloudflare Worker + Durable Object 30人联机版（含多人联机篮球同步）
├── index.html                       # 网页单人漫游入口
├── 启动漫游.cmd                      # 克隆后无需下载任何附件，直接双击即可在浏览器漫游与打篮球！
└── 启动本地联机测试.cmd               # 本地联机开发调试启动脚本（需 Node.js + Wrangler）
```

### 新增亮点：NBA 2K 风格街头篮球系统（单人 + 联机双版本同步）
- **全校 16 片真实篮球场、32 个真实 3D 篮架**（十片篮球场、露天球场、跑道东球场、体育馆南馆室内球场）自动识别并随机刷新 12 颗篮球；
- 走近地面篮球按 **`E`** 拾取自动进入 **NBA 2K 街头篮球模式**（按 **`R`** 放球随时回到自由漫游）：
  - **2K 标志性视觉 UI**：角色脚下动态指示环（Turbo 体力弧 + Takeover 火热主宰槽 + 绿条星芒）、角色身侧弧形投篮条（Green-or-Miss 绿条定胜负）、出手时机与防守干扰度反馈、右上角 2K 转播级技术统计面板与 Teammate Grade、进球高光横幅及 Web Audio 刷网/欢呼/暴扣音效；
  - **毫米级骨骼真跟手**：7 套写实角色 + 小奶蛙全量适配前臂旋前/旋后手掌平压与十指微曲包球；
  - **全套 NBA 2K 技术动作**：`C` 体前大变向、`W+C` 360° 转身过人、`S+C` 背后运球回拉（均触发第一步爆发加速）、`S+投篮` 后撤步后仰跳投、轻点假动作、禁区 `Shift+投篮` 战斧滑翔暴扣、`A/D+投篮` 欧洲步上篮、直接投篮三步飞身上篮、`右键/Q` 传球、无球按住右键贴身防守、`E` 抢断、`Space` 起跳盖帽与摘篮板；
  - **联机权威同步**：`联机网页版/worker.mjs` 房间级维护 12 颗权威篮球持有权、抢断仲裁、盖帽、抛物线弹道广播与防重进球播报。

---

## 二、28 个独立建模模块分工表（`modeling/modules/`）

| 编号 | 文件名 | 对应建筑 / 区域 | 说明 |
| :--- | :--- | :--- | :--- |
| 01 | `01_terrain_roads.blend` | 地形、交通骨架、蜿蜒砖路、石刻与地库灯具 | 全校底图基准 |
| 01b | `01b_east_gate.blend` | 东门岗亭与通道 | 独立建筑 |
| 02a | `02a_south_gate.blend` | 南门（四塔三跨） | 独立建筑 |
| 02b | `02b_central_axis.blend` | 中轴铺装与礼仪景观 | 独立广场 |
| 02c | `02c_huide_building.blend` | 汇德楼（含裙房、双翼、门廊、小卖部、观景廊） | 独立建筑 |
| 03a | `03a_longhu_bridge_walkways.blend` | 龙湖桥、临水步道、挑台、垂柳与标语 | 龙湖水系 |
| 03b | `03b_dajiang_pavilion.blend` | 大将亭 | 独立亭台 |
| 03c | `03c_lotus_pavilion.blend` | 荷花亭 | 独立亭台 |
| 04a | `04a_qide_building.blend` | 启德楼（教学西一） | 独立教学楼 |
| 04b | `04b_mingde_building.blend` | 明德楼（教学西二） | 独立教学楼 |
| 04c | `04c_lide_building.blend` | 立德楼（教学东） | 独立教学楼 |
| 04d | `04d_hongde_hall.blend` | 弘德楼报告厅 | 独立建筑 |
| 05a | `05a_gymnasium.blend` | 体育馆（南北馆与主席台） | 独立建筑 |
| 05b | `05b_track_field.blend` | 田径场（跑道、足球场、看台） | 独立操场 |
| 05c | `05c_courts_misc.blend` | 全部露天球场、篮球场、排球场、通信塔 | 球场区 |
| 06 | `06_nanyuan_canteen.blend` | 南苑食堂 | 独立食堂 |
| 07 | `07_dongyuan_canteen.blend` | 东苑食堂 | 独立食堂 |
| 08a | `08a_beiyuan_canteen.blend` | 北苑食堂 | 独立食堂 |
| 08b | `08b_training_building.blend` | 培训楼 | 独立建筑 |
| 08c | `08c_staff_apartments.blend` | 周转房（三栋十六层） | 独立建筑 |
| 08d | `08d_wenyuan.blend` | 文苑（沿街展板及曲径） | 独立景观 |
| 09 | `09_dorm_shangde.blend` | 尚德园 | 独立宿舍园 |
| 10 | `10_dorm_kunde.blend` | 坤德园 | 独立宿舍园 |
| 11 | `11_dorm_houde.blend` | 厚德园 | 独立宿舍园 |
| 12 | `12_dorm_qiande.blend` | 乾德园 | 独立宿舍园 |
| 13 | `13_dorm_walkways.blend` | 四德园公共院侧步道 | 独立步道 |
| 14 | `14_foliage_trees.blend` | 全校林带与树木植被 | 独立植被 |
| 15 | `15_lights_cameras.blend` | 暮色灯光、太阳光与复核相机 | 灯光相机 |

---

## 三、全员建模 5 条铁规矩（务必遵守）

1. **统一 Blender 版本**：全员使用相同大版本（当前基准为 Blender 5.2），并在 `编辑 -> 偏好设置 -> 保存与加载` 中勾选 **压缩文件（Compress File）**。
2. **只改自己领走的 `.blend`，绝不重命名**：历史版本靠 Git 保留，千万不要另存为 `xxx_新版2.blend`，否则总装链接会断开。
3. **新增模型必须放进 `MOD_...` 主集合内**：
   - 除 `01_terrain_roads.blend` 外的每个子文件都自带只读锁定集合 **`REF_地形道路参考_勿改`**，只用于帮你对齐马路和地面高程，总装不会导入它。
   - 你新加的建筑/小品必须放在 **`MOD_...`** 集合下面，总装打开才会自动同步显示！
4. **新增贴图统一放进 `modeling/textures/`**：不要引用你桌面或其它盘符的贴图，保存前确认 `文件 -> 外部数据 -> 路径设为相对路径`。
5. **总装文件只看勿改**：`campus_master.blend` 仅由仓库管理员维护链接和导出；队友可在本地打开查看全校拼接效果，但不要覆盖提交它。

---

## 四、如何合并出最新漫游大地图（总负责人操作）

1. 审核并合并队友提交的 PR 到 `main` 分支后，在 GitHub Desktop 点 **`Pull`** 拉取最新文件；
2. 打开 `modeling/campus_master.blend` 检查全校拼接效果（如有全新模块文件，在总装里 `文件 -> 关联 (Link)` 进其 `MOD_` 集合并保存）；
3. 双击 `modeling/一键导出漫游GLB.cmd`，自动生成最新 `模型/campus.glb` 以及无损压缩版 `模型/campus.glb.gz`（~32 MB）；
4. 双击根目录 `启动漫游.cmd` 预览，确认无误后直接提交并推送 `模型/campus.glb.gz`，队友 `Pull` 后无需下附件即可直接双击玩最新版。
