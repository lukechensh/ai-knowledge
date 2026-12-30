# AI 验证笔记 设计规范

更新：2026-12-29

所有改动都要符合这份规范，并通过 `npm run lint`。带「lint」的规则由脚本检查，后面是报错时的规则名；其余由改动的人对照截图核对。

## 方向
一叠放在暖白桌面上的实验记录纸：白纸、黑字、荧光笔。纸上只写主张、数据和疑点。（用户确认，2026-12-28 选定方案 A）

## 品牌资产（不动）
- 荧光黄 `--y`、墨黑 `--k`、暖白底 `--bg`（用户确认）
- 首页主标题「谁的说法，经得起验证」和右侧三张叠放的记录纸（用户确认）
- Logo 是熟睡的小猫和沙发背景，圆形，文件为 `assets/logo.png`；页头显示 44px，左侧图、右侧站名，不加边框和阴影（用户确认，2026-12-29）
- 浏览器标签页图标单独用猫脸特写，脸转正，文件为 `assets/favicon.png`（用户确认，2026-12-29）
- 标题字体是网站自带的特粗 Noto Sans SC 与 Inter Tight，出现新字后运行 `npm run fonts`（用户确认）

## 语义角色
变量都在 `assets/style.css` 开头的 `:root`，取值以代码为准。

**颜色**（lint：`color-token`、`css-variable`）
- 颜色只在 `:root` 定义，其他地方一律用变量；没有合适的变量，先在这里加一条用途再用（Agent 推断）
- `--k`：正文、标题、主数据条、黑色卡片（Agent 推断）
- `--t`：次要文字，例如日期、说明、表头（Agent 推断）
- `--y`：只用来标重点，即当前位置、关键词、结论框、「已复现」和最后一步；不当大面积背景（Agent 推断）
- `--bar`：对照组的数据条；主数据条用 `--k`，不用颜色区分模型或类别（Agent 推断）
- `--warm`、`--cream`：卡片底色；有对照数据的宽卡片用 `--cream`（Agent 推断）
- `--squares`：方格纸，只表示「缺数据、对照组或底层纸张」（Agent 推断）

**字体**（lint：`font-family`、`type-scale`）
- 正文用 `--body`，标题和大数字用 `--dis`，代码用等宽字体（Agent 推断）
- 正文 17px，辅助文字 14 到 16px，任何文字不小于 14px；完整字号表在 `scripts/lint.mjs` 的 `SIZES`（Agent 推断）

**形状与阴影**（lint：`radius`、`shadow`）
- 纸张 5px，首页卡片 24px，数据条 2px，代码 4px，圆点 50%（Agent 推断）
- 阴影只用 `--shade`，只给纸张；不靠描边分组（用户确认，2026-12-28 反馈缺少高级感）

**动效与滚动**（lint：`easing`、`important`、`sticky`、`breakpoint`）
- 缓动只用 `--ease`；系统设为减少动态效果时全部关闭（Agent 推断）
- 吸顶只用于论文目录，以及项目、人物、里程碑的左栏标题；文章章节标题不吸顶（用户确认，2026-12-28 反馈标题压住正文）
- 断点只有 1180px、860px、375px（Agent 推断）

## 页面类型
每个 Markdown 开头写 `title`、`desc`、`layout`（lint：`front-matter`）。

| `layout` | 用途 | 样板页面 |
|---|---|---|
| `home` | 首页索引 | `content/index.md` |
| `article` | 单篇论文、长文或知识页，带目录 | `content/papers/skillhone.md`、`content/guides/rules-to-checks.md` |
| `fields` | 多条记录，按栏目写 | `content/projects.md` |
| `timeline` | 按日期排列的事件 | `content/milestones.md` |

## 双语
- 中文在 `content/`，网址不变；英文在 `content/en/`，同名同目录，网址加 `/en/`。默认中文，不按浏览器语言自动跳转（用户要求双语，2026-12-29；做法为 Agent 推断）
- 页头右侧的语言按钮跳到同一页的另一种语言，并保留当前章节（Agent 推断）
- 改中文时同一次提交里改英文。两边的章节、状态、链接、组件、表格行数和数字必须一致，英文页不留未翻译的中文，代码除外（lint：`translation`）（Agent 推断）
- 英文栏目名：Claim、How it works、Evidence、Smallest test、Sources；状态：Not tested、Not reproduced、Partly reproduced、Reproduced（lint：`field-label`、`status`）（Agent 推断）
- 英文大标题加大词距，手机上的英文卡片更高，避免单词粘连和文字相碰（Agent 推断）
- 界面文字统一写在 `scripts/build.mjs` 的 `LANG`（Agent 推断）

## 可用组件
内容里只用下面这些，不直接写 HTML（lint：`raw-html`、`block`、`unknown-class`、`inline-style`、`css-unused`）。

- `sheet`：首页记录纸，只在首页用一次（Agent 推断）
- `entries`：首页卡片，格式见 `content/index.md`；总数为单数时，最后一张占满整行（Agent 推断）
- `bars`：条形图，数值 0 到 100，每张图标明满分或单位（lint：`bars`）（Agent 推断）
- `steps`：流程，最后一步是结果；`arms`：两组对照，右边是对照组（Agent 推断）
- `prompt`：可复制的提示词，第一行写「标题 | 是否测试过和预计用量」，右侧是黑色复制按钮；长文自动换行，不横向滚动（lint：`prompt`）（用户要求提供提示词，样式为 Agent 推断）
- 引用块：黄色结论框，每页最多一个（lint：`callout`）（Agent 推断）
- 除 Logo 外，图片还没有样式，需要时先在这里补规范（lint：`image`）（Agent 推断）

## 内容写法
- 页面说明 `desc` 最多 60 字，英文最多 140 个字符（lint：`lede-length`）（Agent 推断）
- 正文只用二级标题，每页一个 h1（lint：`heading`）（Agent 推断）
- 时间线每行三列：日期、事件、说明；日期写 `MM-DD`，跨天写开始日期，范围放进说明（lint：`timeline-row`）（Agent 推断）
- 记录页的栏目只用主张、原理、证据、最小实验、来源（lint：`field-label`）（Agent 推断）
- 中文后面用全角标点，不用 emoji（lint：`punctuation`、`emoji`）（Agent 推断）
- 验证状态只有未验证、未复现、部分复现、已复现；论文页标成后三种时，要链接 `experiments/` 里的原始记录（lint：`status`）（用户确认，验证优先）

## 浏览器检查
`npm run lint:render` 用 1440、1024、390、320 四种宽度打开每个页面，从头滚到尾。

- 没有横向滚动，文字不超出屏幕（lint：`overflow`）（Agent 推断）
- 滚动时文字不互相重叠（lint：`text-overlap`）（用户确认）
- 实际显示的字号不小于 14px，代码除外；页面脚本不报错（lint：`type-scale`、`script-error`）（Agent 推断）

## 改动流程
1. 改 `content/`、`assets/` 或 `scripts/`，不直接改 `docs/`。
2. 运行 `npm run build`，再运行 `npm run lint`。
3. 改了样式或新增页面时，运行 `npm run lint:render`，并看桌面和手机截图。
4. 提交时自动检查即将提交的内容，推送时再做浏览器检查，不通过就停下。新克隆的仓库先运行一次 `npm ci && npm run hooks`。
5. 需要破例时先改这份规范和 `scripts/lint.mjs`，写明原因，再改页面；不跳过提交检查。
