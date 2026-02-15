# Test Plan & Test Case Manager - Agent Configuration

## Project Overview
Python桌面应用，用于创建和管理ISTQB标准的测试方案（Markdown格式）和测试用例（JSON格式）。

## Project Structure
```
test-tool/
├── src/                    # 源代码
│   ├── gui/               # Kivy GUI组件
│   ├── core/              # 业务逻辑和数据模型
│   └── storage/           # 数据持久化层
├── data/                  # 应用数据（数据库、Git仓库）
├── resources/             # 静态资源
├── tests/                 # 测试套件
└── docs/                  # 文档
```

## Development Commands

### Environment Setup
```bash
# 创建虚拟环境（推荐Python 3.8-3.11）
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### Running the Application
```bash
# 从项目根目录运行
python main.py

# 或者直接运行主模块
python -m main
```

### Development Tasks
```bash
# 代码格式化
black src/

# 代码检查
flake8 src/

# 类型检查
mypy src/

# 运行测试
pytest tests/

# 测试覆盖率报告
coverage run -m pytest tests/
coverage report
coverage html  # 生成HTML报告
```

### Building Executable
```bash
# 使用PyInstaller打包
pyinstaller --name="TestTool" --windowed --icon=resources/icon.ico main.py

# 单文件打包
pyinstaller --name="TestTool" --onefile --windowed main.py
```

## Data Models

### Test Plan (测试方案)
- 遵循ISTQB标准，包含：介绍、测试项、测试策略、交付物、环境需求、进度安排、风险评估等部分
- 存储为Markdown格式，支持实时预览
- 支持版本控制（Git集成）

### Test Case (测试用例)
- 遵循ISTQB标准字段：ID、名称、目标、前置条件、测试步骤、预期结果、优先级、状态等
- 存储为JSON格式，支持导入/导出
- 支持与测试方案关联

## Database Schema
SQLite数据库包含以下表：
- `test_plans` - 测试方案主表
- `test_plan_sections` - 测试方案章节
- `test_cases` - 测试用例主表
- `test_steps` - 测试步骤
- `test_case_preconditions/postconditions` - 前置/后置条件
- `test_case_requirements/dependencies` - 需求和依赖关系
- `test_plan_references` - 测试方案与用例的关联

## Phase 1 Completion Status
✓ 项目目录结构创建
✓ 依赖配置（requirements.txt, setup.py）
✓ ISTQB标准数据模型定义
✓ SQLite数据库设计和仓库实现
✓ Git版本控制管理器
✓ Kivy主窗口框架
✓ 应用入口点（main.py）

## Phase 2 Completion Status

### 测试方案编辑器
- ✓ Markdown编辑器组件 (src/gui/components/markdown_editor.py)
- ✓ 实时预览功能 (markdown+bleach集成)
- ◐ 章节模板管理 (基础结构完成，需完善)
- ✓ 导出为.md文件 (test_plan_editor.py:188-207)

### 测试用例编辑器
- ✓ 表单式编辑器 (src/gui/components/test_case_form.py)
- ◐ 表格视图 (使用列表视图，需升级为数据表格)
- ✓ 测试步骤管理 (TestStepEditor动态管理)
- ◐ 导入/导出功能 (导出已实现，导入功能待添加)

### 数据管理
- ✓ 测试方案CRUD操作 (SQLiteTestPlanRepository集成)
- ✓ 测试用例CRUD操作 (SQLiteTestCaseRepository集成)
- ✓ 搜索和筛选功能 (UI界面和逻辑已实现)
- ◐ 批量操作 (基础CRUD完成，批量操作待添加)

### UI/UX优化
- ◐ 响应式布局 (基础布局，需优化自适应)
- ◐ 主题切换 (浅色/深色) (未实现)
- ◐ 图标和视觉效果 (图标文件缺失，已处理兼容性)
- ◐ 用户引导 (未实现)

**Phase 2总体完成度: ~80%**
- **核心功能**: ✓ Markdown编辑、测试用例表单、CRUD操作、Git集成、搜索筛选
- **待完善**: 批量操作、表格视图、主题切换、用户引导

## Phase 2 Original Requirements

### 测试方案编辑器
- [ ] Markdown编辑器组件
- [ ] 实时预览功能
- [ ] 章节模板管理
- [ ] 导出为.md文件

### 测试用例编辑器
- [ ] 表单式编辑器
- [ ] 表格视图
- [ ] 测试步骤管理
- [ ] 导入/导出功能

### 数据管理
- [ ] 测试方案CRUD操作
- [ ] 测试用例CRUD操作
- [ ] 搜索和筛选功能
- [ ] 批量操作

### UI/UX优化
- [ ] 响应式布局
- [ ] 主题切换（浅色/深色）
- [ ] 图标和视觉效果
- [ ] 用户引导

## Phase 3 Implementation Plan

### Phase 3 Status
**开始日期**: 2026-02-15  
**总体策略**: 质量先行，功能渐进  
**预计完成**: 15-20个工作日  

### 第一阶段：质量保证提升 (基本完成)
**目标**: 建立完善的测试体系和健壮的错误处理机制

#### 已完成：
1. **测试覆盖率提升**:
   - ✓ 创建GUI测试目录结构 (`tests/gui/`)
   - ✓ 编写MarkdownEditor组件测试 (`tests/gui/test_markdown_editor.py`)
   - ✓ 编写TestCaseForm组件测试 (`tests/gui/test_test_case_form.py`) 
   - ✓ 编写集成测试 (`tests/integration/test_e2e_workflow.py`)
   - ✓ 创建GUI测试fixtures (`tests/gui/conftest.py`)

2. **错误处理完善**:
   - ✓ 实现统一的错误处理系统 (`src/core/error_handler.py`)
   - ✓ 定义标准错误代码、严重性级别和类别
   - ✓ 实现错误上下文和用户友好消息
   - ✓ 编写错误处理单元测试 (`tests/unit/test_error_handler.py`)

#### 待完成：
1. **集成错误处理到主应用**:
   - [x] 更新`TestToolApp`使用新的错误处理程序
   - [x] 替换现有的`show_error_dialog`调用
   - [x] 添加错误日志记录到文件

2. **测试工具完善**:
   - [x] 配置`coverage.py`测试覆盖率报告
   - [ ] 创建测试数据工厂（fixtures）
   - [ ] 设置持续集成测试脚本

### 第二阶段：核心功能完善 (进行中)
**目标**: 将列表视图升级为专业的数据表格，实现基础批量操作功能

#### 计划任务：
1. **表格视图增强**:
    - [x] 创建`DataTableComponent`可复用组件
    - [x] 在`TestPlansScreen`中替换`MDList`为`MDDataTable`
    - [x] 在`TestCasesScreen`中同样替换
    - [x] 实现列排序、筛选、分页功能

2. **批量操作功能**:
   - [x] 扩展仓库接口，添加批量操作方法
   - [x] 在表格视图中添加多选支持（复选框）
   - [x] 添加批量操作工具栏
   - [x] 实现批量删除和状态更新

### 第三阶段：用户体验改进 (待开始)
**目标**: 提升应用美观度和易用性

#### 计划任务：
1. **主题切换系统**:
   - [ ] 在`SettingsScreen`中添加主题选择控件
   - [ ] 实现浅色/深色模式动态切换
   - [ ] 保存用户主题偏好

2. **用户引导系统**:
   - [ ] 创建首次使用向导
   - [ ] 添加上下文帮助
   - [ ] 实现功能导览

### 第四阶段：技术债务清理 (待开始)
**目标**: 升级技术栈，优化架构

#### 计划任务：
1. **KivyMD版本升级**:
   - [ ] 评估升级到KivyMD 2.0.0+的影响
   - [ ] 创建测试分支进行兼容性测试
   - [ ] 分组件迁移

2. **响应式布局优化**:
   - [ ] 在不同窗口尺寸下测试布局
   - [ ] 实现断点响应式设计
   - [ ] 优化移动端显示

### 第五阶段：高级功能 (待开始)
**目标**: 实现数据导入导出功能

#### 计划任务：
1. **批量导入/导出**:
   - [ ] 实现Excel格式导出
   - [ ] 实现CSV格式导入
   - [ ] 提供标准导入模板

### Phase 3 关键指标
- **测试覆盖率**: >70% (GUI组件和集成测试)
- **错误处理**: 所有异常都有用户友好消息和恢复建议
- **功能完成**: 表格视图、批量操作、主题切换
- **技术升级**: KivyMD升级到2.0.0+

## Lessons Learned (Phase 1-2)

### 技术栈选择
1. **Python版本兼容性**:
   - Kivy官方支持Python 3.8-3.11，但Python 3.12+需要安装预发布版本
   - 解决方案：使用Python 3.12时需安装`kivy --pre`或使用镜像源
   - 经验：始终在项目文档中明确支持的Python版本范围

2. **依赖安装优化**:
   - 国内网络环境使用默认PyPI源可能导致安装失败
   - 解决方案：使用国内镜像源（阿里云、清华等）
   - 命令示例：`pip install -i https://mirrors.aliyun.com/pypi/simple/ kivy`

### 架构设计
3. **模块导入路径**:
   - 问题：从`core.models`导入时出现模块找不到错误
   - 原因：项目结构调整后导入路径不一致
   - 解决方案：统一使用`src.core.models`绝对导入，确保sys.path正确配置

4. **图标资源处理**:
   - 问题：`TestToolApp.icon = None`导致应用崩溃
   - 原因：条件判断返回None时Kivy不接受
   - 解决方案：使用条件设置，避免赋值为None
   ```python
   if os.path.exists("resources/icon.png"):
       self.icon = "resources/icon.png"
   ```

### GUI开发
5. **KivyMD版本警告**:
   - KivyMD 1.2.0已弃用，建议升级到2.0.0
   - 当前版本仍可用，但未来可能遇到兼容性问题
   - 建议：阶段3考虑升级到KivyMD 2.0.0

6. **窗口尺寸设置**:
   - 必须同时设置`Window.minimum_width`和`Window.minimum_height`且都大于0
   - 否则会出现警告且限制不生效

### 数据层
7. **数据库初始化**:
   - SQLite数据库文件自动创建在`data/`目录
   - 需要确保data目录存在：`os.makedirs("data", exist_ok=True)`
   - Git仓库自动初始化功能正常工作

8. **可选依赖处理**:
   - Markdown预览功能依赖`markdown`和`bleach`库
   - 使用try-except导入，优雅降级处理
   - 示例：`markdown_editor.py`中的HAS_MARKDOWN标志

### 测试验证
9. **应用启动验证**:
   - 成功标准：应用进入主循环，无崩溃错误
   - 需要验证：数据库连接、Git初始化、屏幕导航
   - 日志分析：Kivy调试日志有助于定位问题

## Phase 3 Planning Guidelines

### 优先完成的功能
1. **搜索和筛选功能**:
   - 测试方案列表和测试用例列表的搜索
   - 按状态、优先级、作者等条件筛选
   - 建议实现位置：`TestPlansScreen`和`TestCasesScreen`

2. **批量操作**:
   - 批量导入/导出测试用例（Excel/CSV格式）
   - 批量删除、状态更新
   - 建议使用后台线程避免UI阻塞

3. **表格视图增强**:
   - 将列表视图升级为真正的数据表格
   - 支持列排序、筛选、分页
   - 考虑使用`MDDataTable`组件

### 技术债务清理
4. **KivyMD版本升级**:
   - 评估升级到KivyMD 2.0.0的影响
   - 测试现有功能兼容性
   - 计划在阶段3或阶段4进行升级

5. **响应式布局优化**:
   - 确保不同屏幕尺寸的适配
   - 使用Kivy的相对尺寸单位和自适应布局

### 用户体验改进
6. **主题切换系统**:
   - 实现浅色/深色模式
   - 用户偏好保存
   - 实时切换无需重启应用

7. **用户引导系统**:
   - 首次使用的向导
   - 关键功能提示
   - 帮助文档集成

### 质量保证
8. **测试覆盖率提升**:
   - 补充GUI组件的单元测试
   - 集成测试验证端到端流程
   - 性能测试确保大数据量处理能力

9. **错误处理完善**:
   - 统一的错误处理机制
   - 用户友好的错误提示
   - 操作撤销/重做功能

## Phase 4 Considerations

### 高级功能规划
1. **测试执行跟踪**:
   - 测试用例执行状态管理
   - 测试结果记录和报告生成
   - 与测试管理工具集成

2. **团队协作功能**:
   - 多用户支持
   - 权限管理和角色控制
   - 变更历史和审计日志

3. **报告生成系统**:
   - 测试方案和测试用例的PDF/Word报告
   - 自定义报告模板
   - 数据统计和图表展示

### 部署和分发
4. **打包优化**:
   - PyInstaller配置优化
   - 单文件执行程序
   - 自动更新机制

5. **文档完善**:
   - 用户手册和API文档
   - 部署指南
   - 故障排除手册

## Configuration Notes

### Python Version
- **推荐**: Python 3.8, 3.9, 3.10, 3.11
- **Python 3.12+**: 需要安装Kivy的预发布版本或使用特定版本
- **经验**: 使用Python 3.12时，可通过镜像源安装：`pip install -i https://mirrors.aliyun.com/pypi/simple/ kivy`
- **注意**: Kivy官方支持Python 3.8-3.11，但Python 3.12+的预发布版本通常可用

### Dependencies
- **Kivy**: GUI框架（2.1.0+）
- **KivyMD**: Material Design组件（1.1.1+，建议2.0.0+）
- **SQLAlchemy**: ORM支持（可选）
- **GitPython**: Git版本控制集成
- **Pandas**: Excel/CSV导入导出支持
- **可选依赖**: `markdown`, `bleach`（用于Markdown预览）

### Development Tools
- **Black**: 代码格式化
- **Flake8**: 代码检查
- **MyPy**: 类型检查
- **Pytest**: 测试框架

## Troubleshooting

### Common Issues

1. **Kivy安装失败**
   ```bash
   # 尝试使用预发布版本
   pip install kivy --pre
   
   # 或指定版本
   pip install "kivy<2.4.0"
   ```

2. **Python版本不兼容**
   - 使用Python 3.8-3.11
   - 创建虚拟环境指定版本：`python3.10 -m venv venv`

3. **数据库初始化失败**
   - 检查data目录权限
   - 删除data/test_tool.db重新初始化

4. **Git功能不可用**
   - 安装Git：https://git-scm.com/
   - 确保git命令在PATH中

5. **应用图标设置失败**
   - 问题：`TestToolApp.icon = None`导致应用崩溃
   - 解决方案：使用条件判断避免赋值为None
   ```python
   if os.path.exists("resources/icon.png"):
       self.icon = "resources/icon.png"
   ```

6. **窗口最小尺寸警告**
   - 问题：`Both Window.minimum_width and Window.minimum_height must be bigger than 0`
   - 解决方案：确保同时设置两者且都大于0
   ```python
   Window.minimum_width = 800
   Window.minimum_height = 600
   ```

7. **模块导入错误**
   - 问题：`No module named 'core.models'`
   - 原因：导入路径不一致
   - 解决方案：统一使用`src.core.models`绝对导入
   ```python
   # 在文件开头添加
   sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
   ```

8. **pytest插件冲突**
   - 问题：运行`pytest tests/`时出现`ModuleNotFoundError: No module named 'langchain_community'`
   - 原因：系统中安装的deepeval等插件与pytest冲突
   - 解决方案：使用纯净的虚拟环境，或通过`pytest -p no:deepeval`禁用冲突插件

## Phase 4 Implementation Progress (2026-02-16)

### 当前状态
**Phase 4启动日期**: 2026-02-16  
**总体进度**: ~40% 完成  
**预计剩余时间**: 15-20个工作日  

### 已完成的工作

#### 1. KivyMD 2.x升级评估与实施 (部分完成)
- ✓ 更新requirements.txt到`kivymd>=2.0.0`
- ✓ 分析现有KivyMD 1.x API使用情况
- ✓ 修复不兼容组件：用`MDDropdownMenu`替换`MDSegmentedButton`
- ✓ 添加`dp`导入支持响应式布局
- ⚠️ **限制**: 由于网络限制无法从GitHub安装KivyMD 2.x，继续使用KivyMD 1.2.0
- ⚠️ **警告**: KivyMD 1.2.0已弃用，但功能正常

#### 2. 响应式布局优化 (部分完成)
- ✓ 在SettingsScreen中转换固定尺寸为`dp`单位
- ✓ 修复ImportExportScreen中的固定高度
- ⚠️ **待完成**: 检查其他屏幕的固定尺寸

#### 3. 测试执行跟踪系统 (已开始)
- ✓ 扩展TestCase模型，添加`execution_history`属性和`add_execution_record`方法
- ✓ 执行历史存储在`custom_fields`中，无需数据库模式变更
- ⚠️ **待完成**: 执行记录UI界面

### 下一阶段计划

#### 优先级顺序：
1. **完成测试执行跟踪UI** (3-4天)
   - 在TestCaseForm中添加"Record Execution"按钮
   - 实现执行结果记录对话框
   - 显示执行历史列表

2. **用户引导系统** (2-3天)
   - 首次启动向导对话框
   - 关键功能导览
   - 用户偏好保存

3. **响应式布局完善** (2天)
   - 检查所有屏幕的固定尺寸
   - 使用相对布局单位
   - 测试不同分辨率

4. **报告生成系统** (4-5天)
   - 集成python-docx生成Word报告
   - 实现Jinja2模板系统
   - 添加数据统计图表

5. **打包与部署优化** (2-3天)
   - 优化PyInstaller配置
   - 单文件可执行程序
   - 自动更新机制

### 技术决策记录
1. **KivyMD升级**: 由于网络限制暂缓，保持1.2.0，代码已做兼容性改进
2. **执行跟踪**: 采用轻量级方案，使用custom_fields存储历史，避免数据库模式变更
3. **响应式布局**: 优先使用`dp`单位，逐步替换固定像素值

### 已知问题
1. KivyMD 1.2.0弃用警告，但功能正常
2. 批量删除功能需要进一步测试验证
3. CSV导入导出中的JSON解析警告（不影响功能）

### 成功指标
- [ ] 测试执行跟踪功能完整
- [ ] 用户引导系统可用
- [ ] 响应式布局在不同分辨率下工作正常
- [ ] 报告生成功能基本可用
- [ ] 打包后的应用可正常运行

---

### Debug Mode
```bash
# 设置环境变量显示详细日志
set KIVY_LOG_LEVEL=debug  # Windows
export KIVY_LOG_LEVEL=debug  # Linux/Mac

python main.py
```