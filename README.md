# tobira-knock

publisher から subscriber へ、AWS IoT Core (MQTT) 経由でデータを送る最小構成です。

```
publisher.py ──▶ AWS IoT Core ──▶ subscriber.py
```

送るデータは次の JSON です。トピックは `knock/data` です。

```json
{"id": 1, "time": 1000}
```

- `id`: 数値。送信元を表します。今は 1 に固定しています（`publisher.py` の `SENDER_ID`）。
- `time`: 数値。時間（ミリ秒）です。今は 1000 に固定しています（`publisher.py` の `TIME_MS`）。

publisher と subscriber は、どちらも AWS へ外向きに TCP 8883 番でつなぎます。受信用のポートを開ける必要はありません。

## ファイル構成

| ファイル | 内容 |
| --- | --- |
| `publisher.py` | 送信側。1 秒ごとに 1 件送ります。 |
| `subscriber.py` | 受信側。届いた `id` と `time` を表示します。 |
| `requirements.txt` | 使うライブラリ（`paho-mqtt`、`python-dotenv`）。 |
| `.env.sample` | 環境変数のひな形。`.env` にコピーして値を入れます。 |
| `policy-publisher.json` | 送信側に許可する操作を書いた AWS IoT ポリシー。 |
| `policy-subscriber.json` | 受信側に許可する操作を書いた AWS IoT ポリシー。 |
| `certs/` | 証明書と秘密鍵。**Git などに上げないでください。** |

## 必要なもの

- Python 3.13（仮想環境は、Python 標準の `venv` で作ります）
- AWS CLI と、AWS IoT を操作できる権限（構築時だけ。試すだけなら `AWSIoTFullAccess`）

## 環境構築

### 1. AWS IoT Core の設定

一度だけ行います。コマンドはすべてこのフォルダで実行します。リージョンは東京（`ap-northeast-1`）です。

1. 接続先のエンドポイントを調べます。

   ```sh
   aws iot describe-endpoint --endpoint-type iot:Data-ATS
   ```

   表示された `endpointAddress` は、あとで `.env` に書きます（「3. 環境変数」を参照）。

2. 証明書と秘密鍵を、送信側用と受信側用に作ります。それぞれ証明書の ARN が 1 行表示されるので控えます。

   ```sh
   mkdir -p certs
   aws iot create-keys-and-certificate --set-as-active \
     --certificate-pem-outfile certs/publisher.cert.pem \
     --private-key-outfile certs/publisher.private.key \
     --query certificateArn --output text
   aws iot create-keys-and-certificate --set-as-active \
     --certificate-pem-outfile certs/subscriber.cert.pem \
     --private-key-outfile certs/subscriber.private.key \
     --query certificateArn --output text
   ```

   秘密鍵はこのときにしか取得できません。なくした場合は証明書を作り直します。

3. ポリシーを登録して、証明書に付けます。`policy-*.json` の中の `AWS_ACCOUNT_ID` は、登録するときに環境変数 `AWS_ACCOUNT_ID` の値（AWS アカウント ID、12 桁の数字）で置き換えます。

   ```sh
   export AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
   aws iot create-policy --policy-name knock-publisher \
     --policy-document "$(sed "s/AWS_ACCOUNT_ID/$AWS_ACCOUNT_ID/g" policy-publisher.json)"
   aws iot create-policy --policy-name knock-subscriber \
     --policy-document "$(sed "s/AWS_ACCOUNT_ID/$AWS_ACCOUNT_ID/g" policy-subscriber.json)"
   aws iot attach-policy --policy-name knock-publisher --target <送信側の証明書のARN>
   aws iot attach-policy --policy-name knock-subscriber --target <受信側の証明書のARN>
   ```

   `attach-policy` は成功すると何も表示しません。

4. Amazon のルート証明書を取得します。

   ```sh
   curl -o certs/AmazonRootCA1.pem https://www.amazontrust.com/repository/AmazonRootCA1.pem
   ```

「モノ」の登録は不要です。証明書とポリシーだけで接続できます。

### 2. Python の環境

送信側と受信側、それぞれのマシンで行います。

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows では、2 行目を `.venv\Scripts\activate` に読み替えます。Raspberry Pi OS などで `python3 -m venv` がエラーになる場合は、先に `sudo apt install python3-venv` を実行します。

ライブラリは `.venv` の中だけに入るので、マシンのほかの Python 環境には影響しません。

### 3. 環境変数

送信側と受信側、それぞれのマシンで行います。`.env.sample` を `.env` という名前でコピーします。

```sh
cp .env.sample .env
```

`.env` を開いて、値を入れます。

| 変数 | 入れる値 |
| --- | --- |
| `AWS_IOT_ENDPOINT` | 接続先のエンドポイント。`aws iot describe-endpoint --endpoint-type iot:Data-ATS` で表示される `endpointAddress` です。 |

```
AWS_IOT_ENDPOINT=xxxxxxxxxxxxxx-ats.iot.ap-northeast-1.amazonaws.com
```

`publisher.py` と `subscriber.py` は、起動時にこのフォルダの `.env` を読み込みます。同じ名前の環境変数がシェルに設定されている場合は、シェルの値が優先されます。`.env` は Git の管理対象から外してあります。

### 4. 各マシンに置くファイル

| マシン | 置くファイル |
| --- | --- |
| 送信側 | `publisher.py`、`requirements.txt`、`.env`、`certs/publisher.cert.pem`、`certs/publisher.private.key`、`certs/AmazonRootCA1.pem` |
| 受信側 | `subscriber.py`、`requirements.txt`、`.env`、`certs/subscriber.cert.pem`、`certs/subscriber.private.key`、`certs/AmazonRootCA1.pem` |

秘密鍵は、使うマシンにだけ置きます。

## 動作確認

1. 受信側を先に起動します。

   ```sh
   source .venv/bin/activate
   python subscriber.py
   ```

2. 送信側を起動します。同じマシンで試す場合は、別のターミナルを開きます。

   ```sh
   source .venv/bin/activate
   python publisher.py
   ```

3. 表示を確かめます。送信側には次のように出ます。

   ```
   sent {"id": 1, "time": 1000}
   sent {"id": 1, "time": 1000}
   ```

   受信側に同じ `id` と `time` が出れば成功です。

   ```
   received 1 1000
   received 1 1000
   ```

4. 止めるときは、それぞれ `Ctrl+C` を押します。

### AWS の画面で確かめる

AWS コンソールの「AWS IoT → テスト → MQTT テストクライアント」で、トピック `knock/data` をサブスクライブします。`publisher.py` を動かしている間、送ったデータが画面に表示されます。

## うまくいかないとき

| 症状 | 確かめること |
| --- | --- |
| 起動してすぐ証明書ファイルのエラーになる | `certs/` に必要な 3 つのファイルがあるか。このフォルダで実行しているか。 |
| 接続できない、タイムアウトする | ネットワークが外向きの TCP 8883 番を通すか。`AWS_IOT_ENDPOINT` の値が正しいか。 |
| 起動してすぐ `KeyError: 'AWS_IOT_ENDPOINT'` になる | `.env` があるか。その中に `AWS_IOT_ENDPOINT` の値を書いたか。このフォルダで実行しているか。 |
| エラーは出ないが、受信側に何も表示されない | ポリシーが証明書に付いているか。コードの `CLIENT_ID` と `TOPIC` が、ポリシーに書いた値と一致しているか。 |
| 接続と切断を繰り返す | 同じ `CLIENT_ID` のプログラムが、ほかで動いていないか。 |

## 注意点

- **クライアント ID**: `knock-publisher` と `knock-subscriber` です。ポリシーがこの ID だけを許可しているので、変えるときはポリシーも変えます。同じ ID で 2 つつなぐと、先につないだほうが切られます。
- **届く順序**: 送った順に届くとは限りません。
