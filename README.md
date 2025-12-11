# ROS2 Launch Strategy

ROS2システムを単一コマンドで起動するための階層化されたLaunch/Config構成のリファレンス実装です。

## 概要

本リポジトリは、ROS2システムの起動構成における以下の要件を満たすための設計パターンを提供します：

- **単一エントリポイント**: 1コマンドでシステム全体を起動
- **Lifecycle対応**: 外部からのLifecycle状態制御をサポート
- **Composable Container**: ノードをコンテナ内で実行し、intra-process通信を活用
- **統一Namespace**: 全ノードを同一Namespaceに配置可能
- **環境切り替え**: シミュレーション/実機の切り替えを容易に

```bash
# 基本起動
ros2 launch ros2_launch_strategy bringup.launch.py

# シミュレーションモード
ros2 launch ros2_launch_strategy bringup.launch.py use_sim:=true

# Namespace指定
ros2 launch ros2_launch_strategy bringup.launch.py namespace:=robot1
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
# 条件分岐の乱立
if use_sim:
    node = Node(package='sim_driver', ...)
else:
    node = Node(package='real_driver', ...)
```

**問題点:**
- Launch内のロジックが複雑化
- 新しい環境追加時の変更箇所が多い
- テストが困難

### 4. Namespace管理の不統一

```python
# 各所でNamespaceを個別指定
Node(namespace='perception', ...)
Node(namespace='planning', ...)  # 異なる命名規則
```

**問題点:**
- トピック名の不整合
- マルチロボット対応が困難
- TF treeの管理が煩雑

---

## 本リポジトリでの解決策

### 解決策1: 階層化されたLaunch構造

```
launch/
├── bringup.launch.py           # エントリポイント（システム全体の起動）
├── subsystems/                 # サブシステム別
│   ├── perception.launch.py    # 認識系ノード
│   ├── planning.launch.py      # 計画系ノード
│   └── control.launch.py       # 制御系ノード
└── include/
    └── common_args.launch.py   # 共通引数定義
```

**効果:**
- 関心の分離（Separation of Concerns）
- サブシステム単位での開発・テスト
- 再利用性の向上

### 解決策2: 階層化されたConfig構造

```
config/
├── bringup.yaml                # システム全体設定
├── defaults/
│   └── common.yaml             # 共通デフォルト値
├── subsystems/
│   ├── perception.yaml         # 認識系パラメータ
│   ├── planning.yaml           # 計画系パラメータ
│   └── control.yaml            # 制御系パラメータ
└── overrides/
    ├── sim.yaml                # シミュレーション用上書き
    └── real.yaml               # 実機用上書き
```

**パラメータ読み込み順序（後優先）:**
1. `defaults/common.yaml` - 基本デフォルト値
2. `subsystems/*.yaml` - サブシステム固有の値
3. `overrides/*.yaml` - 環境固有の上書き値

### 解決策3: 条件付きコンテナによる環境切り替え

```python
# シミュレーション用コンテナ
container_sim = ComposableNodeContainer(
    ...,
    condition=IfCondition(use_sim),
)

# 実機用コンテナ
container_real = ComposableNodeContainer(
    ...,
    condition=UnlessCondition(use_sim),
)
```

**効果:**
- Launch内の条件分岐が明確
- 環境ごとのノード構成を分離
- 新環境追加が容易

### 解決策4: GroupActionによる統一Namespace

```python
bringup_group = GroupAction([
    PushRosNamespace(namespace),

    IncludeLaunchDescription(...),  # perception
    IncludeLaunchDescription(...),  # planning
    IncludeLaunchDescription(...),  # control
])
```

**効果:**
- 全ノードに一括でNamespace適用
- マルチロボット対応が容易
- トピック名の一貫性を保証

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
            extra_arguments=[{'use_intra_process_comms': True}],
            ...
        ),
    ],
)
```

**利点:**
- **intra-process通信**: 同一コンテナ内のノード間でゼロコピー通信
- **リソース効率**: プロセス数削減によるメモリ使用量低減
- **Lifecycle統合**: コンテナ単位でのLifecycle管理

### Lifecycle Management

`bringup.yaml`でLifecycle Managerの設定を定義：

```yaml
lifecycle_manager:
  ros__parameters:
    autostart: true
    bond_timeout: 4.0
    node_names:
      - "camera_node"
      - "lidar_node"
      # ... 起動順序で列挙
```

外部からの状態制御：
```bash
# ノードをアクティブ化
ros2 lifecycle set /camera_node activate

# 全ノードの状態確認
ros2 lifecycle nodes
```

### パラメータのワイルドカード設定

`defaults/common.yaml`で全ノードに共通設定を適用：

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
│   └── include/
│       └── common_args.launch.py   # 共通Launch引数
├── config/
│   ├── bringup.yaml                # Lifecycle Manager設定
│   ├── defaults/
│   │   └── common.yaml             # TF frame、QoS等の共通設定
│   ├── subsystems/
│   │   ├── perception.yaml         # センサードライバ設定
│   │   ├── planning.yaml           # プランナー設定
│   │   └── control.yaml            # コントローラ設定
│   └── overrides/
│       ├── sim.yaml                # use_sim_time: true 等
│       └── real.yaml               # ハードウェア固有設定
└── tools/
    └── visualize_launch.py         # Launch構造可視化ツール
```

### Launch引数一覧

| 引数 | デフォルト | 説明 |
|------|-----------|------|
| `namespace` | `''` | 全ノードに適用するNamespace |
| `use_sim` | `false` | シミュレーションモード切り替え |
| `log_level` | `info` | ログレベル (debug/info/warn/error/fatal) |
| `common_params_file` | `config/defaults/common.yaml` | 共通パラメータファイル |
| `override_sim_params_file` | `config/overrides/sim.yaml` | シミュレーション用上書き |
| `override_real_params_file` | `config/overrides/real.yaml` | 実機用上書き |

### サブシステム別ノード構成

#### Perception (認識)
| ノード | 役割 |
|--------|------|
| `camera_node` | カメラドライバ |
| `lidar_node` | LiDARドライバ |
| `detector_node` | 物体検出 |
| `pointcloud_processor_node` | 点群処理 |

#### Planning (計画)
| ノード | 役割 |
|--------|------|
| `planner_node` | 経路計画 (RRT*, etc.) |
| `costmap_node` | コストマップ生成 |
| `bt_executor_node` | Behavior Tree実行 |

#### Control (制御)
| ノード | 役割 |
|--------|------|
| `motor_node` | モータードライバ |
| `follower_node` | 経路追従 (Pure Pursuit, etc.) |
| `odometry_node` | オドメトリ計算 |

### 使用例

```bash
# 基本起動（実機モード）
ros2 launch ros2_launch_strategy bringup.launch.py

# シミュレーションモード
ros2 launch ros2_launch_strategy bringup.launch.py use_sim:=true

# マルチロボット（robot1, robot2）
ros2 launch ros2_launch_strategy bringup.launch.py namespace:=robot1 &
ros2 launch ros2_launch_strategy bringup.launch.py namespace:=robot2 &

# デバッグログ有効
ros2 launch ros2_launch_strategy bringup.launch.py log_level:=debug

# カスタムパラメータファイル
ros2 launch ros2_launch_strategy bringup.launch.py \
    common_params_file:=/path/to/custom_common.yaml
```

---

## ライセンス

Apache-2.0

## 作成者

Glauca
