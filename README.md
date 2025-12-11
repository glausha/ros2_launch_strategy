# ROS2 Launch Strategy

ROS2システムを単一コマンドで起動するための階層化されたLaunch/Config構成のリファレンス実装です。

## 概要

本リポジトリは、ROS2システムの起動構成における以下の要件を満たすための設計パターンを提供します：

- **単一エントリポイント**: 1コマンドでシステム全体を起動
- **プロファイルベース構成**: 複数のYAMLバージョンを単一引数で切り替え
- **Lifecycle自動制御**: Launch時にノードの状態遷移を自動管理
- **Composable Container**: ノードをコンテナ内で実行し、intra-process通信を活用
- **統一Namespace**: 全ノードを同一Namespaceに配置可能

```bash
# 基本起動（シミュレーション、自動アクティブ化）
ros2 launch ros2_launch_strategy bringup.launch.py

# v2ハードウェアで実機起動
ros2 launch ros2_launch_strategy bringup.launch.py profile:=real_v2

# 手動Lifecycle制御モード（ノードはunconfigured状態で起動）
ros2 launch ros2_launch_strategy bringup.launch.py autostart:=false
```

---

## 一般的なROS2 Launch構成の問題点

### 1. フラットなファイル構成

```
# よくある問題のある構成
launch/
├── robot.launch.py      # 全てが1ファイルに集約
config/
└── params.yaml          # 全パラメータが1ファイル
```

**問題点:**
- ファイルが肥大化し、可読性・保守性が低下
- サブシステム単位での変更が困難
- チーム開発時のコンフリクトが頻発

### 2. パラメータの散在

```python
# ハードコードされたパラメータ
ComposableNode(
    parameters=[{
        'max_velocity': 1.0,  # ここに直接記述
        'use_sim_time': True,
    }]
)
```

**問題点:**
- 環境ごとの設定切り替えが困難
- パラメータの一覧性がない
- 同一パラメータの重複定義

### 3. 環境依存の分岐が複雑

```python
# 条件分岐の乱立 + コード重複
container_sim = ComposableNodeContainer(
    ...,
    condition=IfCondition(use_sim),
)
container_real = ComposableNodeContainer(  # ほぼ同じ定義
    ...,
    condition=UnlessCondition(use_sim),
)
```

**問題点:**
- Launch内のロジックが複雑化
- sim/real の2パターンに限定
- ハードウェアバージョン違い（v1, v2等）に対応困難

### 4. 複数YAMLファイルの管理

```python
# 複数のファイルパスを引数で渡す
launch_arguments={
    'common_params_file': common_params,
    'subsystem_params_file': subsystem_params,
    'override_sim_params_file': override_sim,
    'override_real_params_file': override_real,
}.items()
```

**問題点:**
- 引数が多すぎて使いにくい
- 新しいバージョン追加時にLaunchファイル修正が必要
- マージ順序が固定的

### 5. Lifecycle管理の手動化

```bash
# 毎回手動でノードをアクティブ化
ros2 lifecycle set /camera_node configure
ros2 lifecycle set /camera_node activate
ros2 lifecycle set /lidar_node configure
# ... 繰り返し
```

**問題点:**
- 起動順序の依存関係を手動で管理
- ヒューマンエラーのリスク
- 自動化・再現性の欠如

---

## 本リポジトリでの解決策

### 解決策1: プロファイルベースの構成システム

```yaml
# config/profiles/real_v2.yaml
profile:
  name: "real_v2"
  description: "Real environment with v2 hardware"

  layers:  # マージ順序を定義（後が優先）
    - base/common.yaml
    - base/lifecycle.yaml
    - subsystems/perception.yaml
    - subsystems/planning.yaml
    - subsystems/control.yaml
    - variants/perception/camera_v2.yaml
    - variants/control/motor_v2.yaml
    - environments/real.yaml
```

**効果:**
- **単一引数で制御**: `profile:=real_v2` だけで全て決定
- **バージョン追加が容易**: YAMLファイル追加のみ、Launchファイル変更不要
- **柔軟なマージ順序**: プロファイルごとに最適な順序を定義

### 解決策2: 階層化されたConfig構造

```
config/
├── base/               # ベース設定（変更頻度低）
│   ├── common.yaml     # TF frame、QoS等
│   └── lifecycle.yaml  # Lifecycle Manager設定
├── subsystems/         # サブシステムデフォルト
│   ├── perception.yaml
│   ├── planning.yaml
│   └── control.yaml
├── variants/           # ハードウェアバージョン違い
│   ├── perception/
│   │   ├── camera_v1.yaml
│   │   └── camera_v2.yaml
│   └── control/
│       ├── motor_v1.yaml
│       └── motor_v2.yaml
├── environments/       # 環境設定
│   ├── sim.yaml
│   └── real.yaml
└── profiles/           # プロファイル定義
    ├── sim_default.yaml
    ├── real_v1.yaml
    └── real_v2.yaml
```

**効果:**
- 関心の分離（Separation of Concerns）
- バージョン管理が明確
- 新規バリエーション追加が容易

### 解決策3: 重複コードの排除

```python
# Before: sim/real で2つのコンテナ定義（153行）
container_sim = ComposableNodeContainer(..., condition=IfCondition(use_sim))
container_real = ComposableNodeContainer(..., condition=UnlessCondition(use_sim))

# After: 単一のコンテナ定義（77行）
container = ComposableNodeContainer(
    composable_node_descriptions=[
        ComposableNode(
            parameters=[params_file],  # マージ済みYAML
            ...
        ),
    ],
)
```

**効果:**
- コード量が約50%削減
- 条件分岐がパラメータ層に移動
- 保守性向上

### 解決策4: GroupActionによる統一Namespace

```python
bringup_group = GroupAction([
    PushRosNamespace(namespace),

    IncludeLaunchDescription(...),  # perception
    IncludeLaunchDescription(...),  # planning
    IncludeLaunchDescription(...),  # control
    IncludeLaunchDescription(...),  # lifecycle_manager
])
```

**効果:**
- 全ノードに一括でNamespace適用
- マルチロボット対応が容易
- トピック名の一貫性を保証

### 解決策5: Lifecycle Managerによる自動制御

```yaml
# config/base/lifecycle.yaml
lifecycle_manager:
  ros__parameters:
    autostart: true
    bond_timeout: 4.0
    node_names:
      - "camera_node"      # 依存関係順に列挙
      - "lidar_node"
      - "detector_node"
      # ...
```

**効果:**
- 起動時に自動で全ノードをアクティブ化
- 依存関係に基づいた順序制御
- Bond監視による障害検知

---

## 特殊な構成情報

### Composable Node Container

各サブシステムはComposable Node Containerとして実装されています：

```python
ComposableNodeContainer(
    name='perception_container',
    package='rclcpp_components',
    executable='component_container',
    composable_node_descriptions=[
        ComposableNode(
            parameters=[params_file],
            extra_arguments=[{'use_intra_process_comms': True}],
            ...
        ),
    ],
)
```

**利点:**
- **intra-process通信**: 同一コンテナ内のノード間でゼロコピー通信
- **リソース効率**: プロセス数削減によるメモリ使用量低減
- **障害分離**: サブシステムごとのコンテナ分離で障害影響範囲を限定

### プロファイルシステムの動作

```
bringup.launch.py
    │
    ▼
ConfigLoader.load_profile("real_v2")
    │
    ├─ base/common.yaml
    ├─ base/lifecycle.yaml
    ├─ subsystems/perception.yaml
    ├─ variants/perception/camera_v2.yaml
    └─ environments/real.yaml
    │
    ▼ (deep merge)
    │
/tmp/ros2_params_real_v2_xxxxx.yaml  ← マージ済み一時ファイル
    │
    ▼
ComposableNode(parameters=[merged_params])
```

### Lifecycle Management

本リポジトリでは`nav2_lifecycle_manager`を使用してノードのライフサイクルを自動管理します。

#### 状態遷移シーケンス

```mermaid
stateDiagram-v2
    direction TB

    state "Unconfigured" as U
    state "Inactive" as I
    state "Active" as A
    state "Finalized" as F

    [*] --> U

    %% Happy Path (起動)
    U --> I: configure()
    I --> A: activate()

    %% Teardown Path (停止・後始末)
    A --> I: deactivate()
    I --> U: cleanup()

    %% Shutdown (終了)
    U --> F: shutdown()
    I --> F: shutdown()
    A --> F: shutdown()

    F --> [*]
```

#### 設定ファイル（base/lifecycle.yaml）

```yaml
lifecycle_manager:
  ros__parameters:
    # 自動起動（true: 自動でactive状態へ、false: unconfiguredで待機）
    autostart: true

    # Bond接続タイムアウト（ノード障害検知）
    bond_timeout: 4.0

    # 管理対象ノード（起動順序）
    # 依存関係を考慮して順序を定義
    node_names:
      # Perception: センサー → 処理
      - "camera_node"
      - "lidar_node"
      - "detector_node"
      - "pointcloud_processor_node"
      # Planning: コストマップ → プランナー
      - "costmap_node"
      - "planner_node"
      - "bt_executor_node"
      # Control: オドメトリ → 追従 → モーター
      - "odometry_node"
      - "follower_node"
      - "motor_node"
```

#### 起動モード

| モード | コマンド | 動作 |
|--------|---------|------|
| 自動起動 | `autostart:=true`（デフォルト） | 全ノードが自動でactive状態に遷移 |
| 手動制御 | `autostart:=false` | ノードはunconfigured状態で待機 |
| Lifecycle無効 | `use_lifecycle_manager:=false` | Lifecycle Managerを起動しない |

#### 外部からの状態制御

```bash
# Lifecycle Managerの状態確認
ros2 lifecycle get /lifecycle_manager

# 個別ノードの状態確認
ros2 lifecycle get /camera_node

# 手動でノードをアクティブ化（autostart:=false時）
ros2 lifecycle set /camera_node configure
ros2 lifecycle set /camera_node activate

# ノードの非アクティブ化
ros2 lifecycle set /camera_node deactivate

# 全ノードの状態一覧
ros2 lifecycle nodes
```

#### Bond監視

Lifecycle Managerはbond機構を使用してノードの健全性を監視します：

- 各ノードはLifecycle Managerとbond接続を確立
- `bond_timeout`秒間応答がない場合、ノード障害と判定
- 障害時は`attempt_respawn_reconnection`設定に基づき再接続を試行

### パラメータのワイルドカード設定

`base/common.yaml`で全ノードに共通設定を適用：

```yaml
/**:
  ros__parameters:
    use_sim_time: false
    base_frame: "base_link"
```

`/**:`はすべてのノードにマッチするワイルドカードです。

---

## 詳細構成

### ディレクトリ構造

```
ros2_launch_strategy/
├── launch/
│   ├── bringup.launch.py           # メインエントリポイント
│   ├── subsystems/
│   │   ├── perception.launch.py    # カメラ、LiDAR、検出
│   │   ├── planning.launch.py      # 経路計画、BT
│   │   └── control.launch.py       # モーター、追従
│   ├── include/
│   │   ├── common_args.launch.py   # 共通Launch引数
│   │   └── lifecycle.launch.py     # Lifecycle Manager
│   └── utils/
│       ├── __init__.py
│       └── config_loader.py        # YAMLマージユーティリティ
├── config/
│   ├── base/
│   │   ├── common.yaml             # TF frame、QoS等の共通設定
│   │   └── lifecycle.yaml          # Lifecycle Manager設定
│   ├── subsystems/
│   │   ├── perception.yaml         # センサードライバ設定
│   │   ├── planning.yaml           # プランナー設定
│   │   └── control.yaml            # コントローラ設定
│   ├── variants/
│   │   ├── perception/
│   │   │   ├── camera_v1.yaml      # USB Camera
│   │   │   └── camera_v2.yaml      # RealSense
│   │   └── control/
│   │       ├── motor_v1.yaml       # PWM制御
│   │       └── motor_v2.yaml       # CAN制御
│   ├── environments/
│   │   ├── sim.yaml                # use_sim_time: true 等
│   │   └── real.yaml               # ハードウェア固有設定
│   └── profiles/
│       ├── sim_default.yaml        # シミュレーション用
│       ├── real_v1.yaml            # 実機 v1ハードウェア
│       └── real_v2.yaml            # 実機 v2ハードウェア
└── tools/
    └── visualize_launch.py         # Launch構造可視化ツール
```

### Launch引数一覧

| 引数 | デフォルト | 説明 |
|------|-----------|------|
| `profile` | `sim_default` | 構成プロファイル名 |
| `namespace` | `''` | 全ノードに適用するNamespace |
| `extra_config` | `''` | 追加でマージするYAMLファイルパス |
| `log_level` | `info` | ログレベル (debug/info/warn/error/fatal) |
| `autostart` | `true` | ノードを自動でactive状態に遷移 |
| `use_lifecycle_manager` | `true` | Lifecycle Managerを有効化 |

### 利用可能なプロファイル

| プロファイル | 説明 |
|-------------|------|
| `sim_default` | シミュレーション環境 |
| `real_v1` | 実機 v1ハードウェア（USB Camera, PWM Motor） |
| `real_v2` | 実機 v2ハードウェア（RealSense, CAN Motor） |

### サブシステム別ノード構成

#### Perception (認識)
| ノード | 役割 | Lifecycle順序 |
|--------|------|--------------|
| `camera_node` | カメラドライバ | 1 |
| `lidar_node` | LiDARドライバ | 2 |
| `detector_node` | 物体検出 | 3 |
| `pointcloud_processor_node` | 点群処理 | 4 |

#### Planning (計画)
| ノード | 役割 | Lifecycle順序 |
|--------|------|--------------|
| `costmap_node` | コストマップ生成 | 5 |
| `planner_node` | 経路計画 (RRT*, etc.) | 6 |
| `bt_executor_node` | Behavior Tree実行 | 7 |

#### Control (制御)
| ノード | 役割 | Lifecycle順序 |
|--------|------|--------------|
| `odometry_node` | オドメトリ計算 | 8 |
| `follower_node` | 経路追従 (Pure Pursuit, etc.) | 9 |
| `motor_node` | モータードライバ | 10 |

### 使用例

```bash
# 基本起動（シミュレーション、自動アクティブ化）
ros2 launch ros2_launch_strategy bringup.launch.py

# v2ハードウェアで実機起動
ros2 launch ros2_launch_strategy bringup.launch.py profile:=real_v2

# v1ハードウェアで実機起動
ros2 launch ros2_launch_strategy bringup.launch.py profile:=real_v1

# 手動Lifecycle制御モード
ros2 launch ros2_launch_strategy bringup.launch.py autostart:=false

# Lifecycle Manager無効（Lifecycleノードを使用しない場合）
ros2 launch ros2_launch_strategy bringup.launch.py use_lifecycle_manager:=false

# マルチロボット（robot1, robot2）
ros2 launch ros2_launch_strategy bringup.launch.py profile:=real_v2 namespace:=robot1 &
ros2 launch ros2_launch_strategy bringup.launch.py profile:=real_v2 namespace:=robot2 &

# デバッグログ有効
ros2 launch ros2_launch_strategy bringup.launch.py profile:=sim_default log_level:=debug

# カスタム設定を追加マージ
ros2 launch ros2_launch_strategy bringup.launch.py \
    profile:=real_v2 \
    extra_config:=/path/to/custom_overrides.yaml
```

### 新しいプロファイルの追加方法

1. `config/profiles/` に新しいYAMLファイルを作成

```yaml
# config/profiles/real_v3.yaml
profile:
  name: "real_v3"
  description: "Real environment with v3 hardware"

  layers:
    - base/common.yaml
    - base/lifecycle.yaml
    - subsystems/perception.yaml
    - subsystems/planning.yaml
    - subsystems/control.yaml
    - variants/perception/camera_v3.yaml  # 新規作成
    - variants/control/motor_v3.yaml      # 新規作成
    - environments/real.yaml
```

2. 必要に応じて `variants/` にハードウェア固有の設定を追加

3. 使用: `ros2 launch ros2_launch_strategy bringup.launch.py profile:=real_v3`

---

## 依存パッケージ

- `rclcpp_components` - Composable Node Container
- `nav2_lifecycle_manager` - Lifecycle管理
- `launch` / `launch_ros` - Launch framework

---

## ライセンス

Apache-2.0

## 作成者

Tshino118,（Glauca）
