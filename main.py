from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import os
from cozepy import Coze, TokenAuth, COZE_CN_BASE_URL
import json

app = Flask(__name__)
CORS(app)

# Coze API 配置
COZE_API_TOKEN = 'pat_DRn8ImDwejdV01uGKUo6cvI3fQxIqc8Fsdvhy6Cgb4CRA2Yz1Y0J0XECcrpAju3k'
WORKFLOW_ID = '7557329887346966564'

# 初始化 Coze 客户端
try:
    coze_client = Coze(
        auth=TokenAuth(token=COZE_API_TOKEN),
        base_url=COZE_CN_BASE_URL
    )
    print("✅ Coze 客户端初始化成功")
except Exception as e:
    print(f"❌ Coze 客户端初始化失败: {e}")
    coze_client = None


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/chat', methods=['POST'])
def chat():
    try:
        user_message = request.json.get('message', '').strip()

        if not user_message:
            return jsonify({
                'success': False,
                'reply': '消息不能为空'
            }), 400

        print(f"📨 收到用户消息: {user_message}")

        if not coze_client:
            return jsonify({
                'success': False,
                'reply': 'AI服务暂不可用，请稍后重试'
            }), 500

        # 使用确认有效的 input 参数
        print("🔄 调用Coze工作流...")
        workflow_result = coze_client.workflows.runs.create(
            workflow_id=WORKFLOW_ID,
            parameters={
                "input": user_message
            }
        )

        ai_reply = extract_reply_from_workflow(workflow_result)

        if ai_reply and "没有检索到任何内容" not in ai_reply:
            print(f"✅ Coze回复: {ai_reply[:100]}...")  # 只打印前100字符避免日志过长
            return jsonify({
                'success': True,
                'reply': ai_reply
            })
        else:
            print("❌ Coze返回空内容")
            return jsonify({
                'success': False,
                'reply': '暂时没有找到相关信息，请尝试换一种问法或询问其他问题。'
            })

    except Exception as e:
        print(f"❌ 处理消息时出错: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'reply': '服务暂时不可用，请稍后重试。'
        }), 500


def extract_reply_from_workflow(workflow_result):
    """从Coze工作流结果中提取回复内容"""
    try:
        if hasattr(workflow_result, 'data') and workflow_result.data:
            data = workflow_result.data

            # 如果data是字符串，尝试解析为JSON
            if isinstance(data, str):
                try:
                    parsed_data = json.loads(data)
                    if isinstance(parsed_data, dict):
                        # 从JSON中提取output
                        if 'output' in parsed_data:
                            return parsed_data['output']
                        elif 'content' in parsed_data:
                            return parsed_data['content']
                        elif 'text' in parsed_data:
                            return parsed_data['text']
                        elif 'response' in parsed_data:
                            return parsed_data['response']
                except json.JSONDecodeError:
                    # 如果不是JSON，直接返回字符串
                    return data

            # 如果data是字典或其他类型
            elif hasattr(data, '__dict__'):
                data_dict = data.__dict__
                if 'output' in data_dict:
                    return data_dict['output']
                elif 'content' in data_dict:
                    return data_dict['content']
                elif 'text' in data_dict:
                    return data_dict['text']

            # 最后尝试直接返回字符串表示
            return str(data) if data else None

        return None
    except Exception as e:
        print(f"❌ 提取回复内容时出错: {e}")
        return None


@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'coze_connected': coze_client is not None
    })


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)