# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
# ==============================================================================
# 第3课：金融级 RAG（检索增强生成）PDF 财报/研报深度阅读与页码溯源引擎
# 核心架构：PyMuPDF 逐页解析 -> 滑动窗口带页码切片(Chunking) -> BM25 金融检索 -> DeepSeek 溯源问答
# ==============================================================================

import os
import re
import fitz  # PyMuPDF 库，用于极速解析 PDF
import jieba
from rank_bm25 import BM25Okapi
from openai import OpenAI

# ------------------------------------------------------------------------------
# 1. OpenRouter 免费模型配置（沿用你第 2 课已跑通的配置）
# ------------------------------------------------------------------------------
import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("OPENROUTER_API_KEY", "").strip()
# 优先读环境变量，未配置则默认走 OpenRouter 官方网关
BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1").strip()
# 允许用户通过环境变量自定义首选模型（兼容切换至 DeepSeek 官方或硅基流动网关）
CUSTOM_MODEL = os.getenv("OPENROUTER_MODEL", "").strip()

FREE_MODELS_POOL = [
    "deepseek/deepseek-chat-v3-0324:free",
    "deepseek/deepseek-r1:free",
    "qwen/qwen-2.5-72b-instruct:free",
    "meta-llama/llama-3.3-70b-instruct:free",
    "google/gemini-2.0-flash-exp:free",
    "openrouter/free"
]

# 若用户在 .env 中指定了自定义模型，则自动插到模型池第一位
if CUSTOM_MODEL and CUSTOM_MODEL not in FREE_MODELS_POOL:
    FREE_MODELS_POOL.insert(0, CUSTOM_MODEL)

FREE_MODELS_POOL = [
    "deepseek/deepseek-chat-v3-0324:free",
    "deepseek/deepseek-r1:free",
    "google/gemini-2.0-flash-exp:free",
    "openrouter/free"
]


# ------------------------------------------------------------------------------
# 辅助模块：如果本地还没有 PDF，自动生成一份 4 页的【跨市场核心资产深度年报摘录.pdf】供测试
# ------------------------------------------------------------------------------
def create_sample_financial_pdf(pdf_path):
    """自动生成一份带真实页码与深度财务细节的测试 PDF 财报"""
    from reportlab.pdfgen import canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.cidfonts import UnicodeCIDFont

    print(f"📝 检测到本地尚无测试 PDF，正在自动生成模拟财报：{pdf_path} ...")
    pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
    c = canvas.Canvas(pdf_path)

    pages_content = [
        # 第 1 页：英伟达 (NVDA) 财报电话会与 10-K 核心纪要
        [
            "【第1页】英伟达 (NVIDIA, NVDA.US) 2026财年最新季度管理层讨论与分析 (MD&A)",
            "1. 数据中心业务与 Blackwell 架构放量节奏：",
            "本季度数据中心营收创下历史新高，同比增长达 83.38%。管理层明确指出，下一代 Blackwell GPU 架构",
            "已全面进入大规模量产交付阶段（Full Production），仅本季度 Blackwell 贡献的营收已突破 110 亿美元，",
            "成为公司历史上爬坡速度最快的新产品线。超大规模云厂商（CSP，包括微软、Meta、谷歌）占数据中心收入约 50%。",
            "2. 毛利率指引与供应链瓶颈说明：",
            "公司当前综合毛利率为 74.67%，营业利润率为 65.21%。CFO Colette Kress 提示，由于 Blackwell 初期",
            "采用复杂的机柜级液冷方案（NVL72）及台积电 CoWoS-L 先进封装产能爬坡，短期毛利率预计将温和回调至 71.0%-72.5%",
            "区间；随着下半年良率提升与规模效应释放，毛利率有望重回 75% 中枢水平。"
        ],
        # 第 2 页：小米集团 (01810.HK) 年报核心经营披露
        [
            "【第2页】小米集团-W (01810.HK) 智能电动汽车与“人车家全生态”专项财报附注",
            "1. 智能电动汽车（SU7 系列）交付量与毛利率表现：",
            "智能电动汽车等创新业务分部本报告期实现高速突破，SU7 系列全年累计交付突破 13.5 万辆，超额完成年初目标。",
            "更令买方机构超预期的是，汽车业务分部毛利率已快速爬升至 18.5%，显著高于同期部分造车新势力水平，",
            "主要得益于自研超级大压铸技术、电池包供应链议价能力的快速释放以及单车 BOM 成本的持续摊薄。",
            "2. 智能手机与 IoT 主业稳健度：",
            "全球智能手机出货量稳居全球前三，高端化战略（4000-6000元价位段）市占率提升至 16.9%。",
            "公司整体综合毛利率维持在 20.87% 的健康水位，账上现金及现金等价物储备充沛，达 1516 亿元人民币。"
        ],
        # 第 3 页：中国平安 (601318.SH / 02318.HK) 寿险改革与资产配置附注
        [
            "【第3页】中国平安 (601318.SH / 02318.HK) 寿险及健康险业务与投资端深度披露",
            "1. 寿险及健康险新业务价值（NBV）核心驱动力：",
            "可比口径下，寿险及健康险业务新业务价值（NBV）同比大幅增长 34.1%。核心驱动力来自“4渠道+3产品”战略落地：",
            "代理人渠道人均新业务价值同比飙升 43.3%，银保渠道新业务价值同比增长 62.7%，“保险+医疗健康/居家养老”",
            "生态赋能贡献了超过 68% 的寿险新业务价值。",
            "2. 险资投资组合与 A/H 股估值折价说明：",
            "截至报告期末，公司保险资金投资组合规模超 5.2 万亿元，综合投资收益率达 5.4%。针对港股 (02318.HK)",
            "市盈率 (4.94x) 较 A 股 (601318.SH, PE 5.87x) 存在约 15% 折价的现象，管理层表示将持续保持稳健增长的",
            "现金分红政策，过去十年累计分红超 3000 亿元，当前港股股息率已具备极强的长线外资吸引力。"
        ],
        # 第 4 页：跨市场重大风险提示与会计审计附注
        [
            "【第4页】重要风险提示与敏感性压力测试（Risk Factors & Footnotes）",
            "1. 地缘政治与出口管制风险（针对半导体与算力供应链）：",
            "若美国商务部工业与安全局（BIS）进一步收紧高性能 AI 加速卡及 HBM 高带宽内存的出口管制限制，",
            "可能对英伟达特定区域定制版芯片（如 H20 系列）的出货造成不确定性冲击。",
            "2. 宏观利率波动与长端国债收益率下行风险（针对保险板块）：",
            "国内 10 年期国债收益率若长期处于低位运行，将对保险公司新增固收资产配置收益率构成再投资压力（利差损风险）。",
            "中国平安已在内含价值（EV）精算假设中主动下调长期投资回报率假设至 4.5%，提前出清潜在利差风险。"
        ]
    ]

    for page_lines in pages_content:
        c.setFont("STSong-Light", 13)
        y_pos = 760
        for line in page_lines:
            c.drawString(50, y_pos, line)
            y_pos -= 32
        c.showPage()

    c.save()
    print("✅ 测试 PDF 财报已生成完毕！（共 4 页，涵盖英伟达、小米、中国平安核心财报细节）\n")


# ------------------------------------------------------------------------------
# 核心模块 1：PDF 逐页解析与带页码滑动窗口切片 (Page-Aware Chunking)
# ------------------------------------------------------------------------------
def parse_pdf_to_chunks(pdf_path, chunk_size=350, overlap=60):
    """
    读取 PDF 每一页，将其切分为固定字数的文本块（Chunks），
    并严格记录每一块对应的【真实 PDF 页码】，为大模型提供溯源依据！
    """
    print(f"📖 [RAG 步骤 1] 正在使用 PyMuPDF 极速解析文档：{pdf_path} ...")
    doc = fitz.open(pdf_path)
    chunks = []

    for page_num in range(len(doc)):
        page = doc[page_num]
        text = page.get_text("text").strip()
        # 清理多余空行
        text = re.sub(r"\n+", "\n", text)
        if not text:
            continue

        # 滑动窗口切片：保证长段落不会在关键数字中间被生硬截断
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunk_text = text[start:end]
            chunks.append({
                "page": page_num + 1,  # 真实页码（从第 1 页开始）
                "content": chunk_text
            })
            start += (chunk_size - overlap)

    print(f"   ✅ 解析完成！共读取 {len(doc)} 页 PDF，切分为 {len(chunks)} 个带页码标签的知识切片。")
    return chunks


# ------------------------------------------------------------------------------
# 核心模块 2：BM25 金融检索引擎（秒级定位最相关的 Top-K 财报原文段落）
# ------------------------------------------------------------------------------
class FinancialRAGRetriever:
    def __init__(self, chunks):
        self.chunks = chunks
        # 对所有切片进行中文分词，构建 BM25 倒排索引
        tokenized_corpus = [list(jieba.cut_for_search(c["content"].lower())) for c in chunks]
        self.bm25 = BM25Okapi(tokenized_corpus)

    def retrieve(self, query, top_k=3):
        """根据用户问题，检索相关性得分最高的 Top-K 个财报原文切片"""
        tokenized_query = list(jieba.cut_for_search(query.lower()))
        scores = self.bm25.get_scores(tokenized_query)

        # 获取得分最高的前 top_k 个索引
        top_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:top_k]

        results = []
        for idx in top_indices:
            results.append({
                "page": self.chunks[idx]["page"],
                "score": round(scores[idx], 2),
                "content": self.chunks[idx]["content"]
            })
        return results


# ------------------------------------------------------------------------------
# 核心模块 3：大模型 Grounded QA（严格基于检索原文回答 + 强制标注页码出处）
# ------------------------------------------------------------------------------
def ask_rag_agent(question, retrieved_chunks):
    """将检索到的财报原文片段组装进 Prompt，要求大模型严格据实回答并标注页码"""
    context_str = ""
    for i, item in enumerate(retrieved_chunks, 1):
        context_str += f"\n--- 【检索片段 {i} | 来源：PDF 第 {item['page']} 页 | 相关性得分：{item['score']}】 ---\n"
        context_str += item["content"] + "\n"

    system_prompt = """
    你是一位严谨的华尔街与香港买方机构首席财报审计与投研 AI 助手。
    你必须【严格且唯一地】基于用户提供的【PDF 财报检索片段】来回答问题。

    【铁律要求（防幻觉与溯源规范）】：
    1. 严禁脑补或使用外部未提供的知识！如果检索片段中没有提到相关数据，请直接回答“当前财报检索片段中未披露该信息”。
    2. 强制页码溯源：你在回答中引用的每一个关键数据、业务进展或管理层表态，必须在句末用加粗括号明确标注页码出处，格式为：**[出处：PDF 第 X 页]**。
    3. 回答结构清晰、分点阐述、专业干练。
    """

    user_prompt = f"""
    以下是从目标公司 PDF 财报/研报中实时检索出的最相关原文片段：
    {context_str}

    【投委会提问】：{question}

    请严格基于上述原文片段进行专业解答，并务必在每条核心结论后标注 **[出处：PDF 第 X 页]**。
    """

    client = OpenAI(
        api_key=API_KEY,
        base_url=BASE_URL,
        default_headers={
            "HTTP-Referer": "https://github.com/AlphaAgent-Workspace",
            "X-Title": "AlphaAgent_RAG_Engine"
        }
    )

    for model_id in FREE_MODELS_POOL:
        try:
            response = client.chat.completions.create(
                model=model_id,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.1  # 极低温，确保 100% 忠于财报原文
            )
            ans = response.choices[0].message.content
            if ans:
                return ans, model_id
        except Exception:
            continue

    return "❌ 免费模型通道暂时繁忙，请稍后再试。", "None"


# ------------------------------------------------------------------------------
# 主程序：交互式财报深读问答工作台
# ------------------------------------------------------------------------------
# ------------------------------------------------------------------------------
# 主程序：自动扫描本地 PDF 财报列表（免手敲文件名！）
# ------------------------------------------------------------------------------
if __name__ == "__main__":
    print("=" * 95)
    print("📚 AlphaAgent 金融级 RAG 财报/研报 PDF 深度阅读与页码溯源引擎")
    print("=" * 95)

    # 1. 自动扫描当前文件夹下所有的 .pdf 文件
    pdf_files = [f for f in os.listdir(".") if f.lower().endswith(".pdf")]

    if not pdf_files:
        # 如果文件夹里没有任何 PDF，才自动生成测试 PDF
        default_pdf = "Sample_CrossMarket_Annual_Report.pdf"
        create_sample_financial_pdf(default_pdf)
        pdf_files = [default_pdf]

    print("\n📂 在当前工作区自动检测到以下 PDF 财报/研报文件：")
    for idx, fname in enumerate(pdf_files, 1):
        print(f"   [{idx}] {fname}")

    choice = input(f"\n👉 请输入你要读取的 PDF 序号（直接按回车默认读取第 [1] 个：{pdf_files[0]}）：\n> ").strip()

    if choice.isdigit() and 1 <= int(choice) <= len(pdf_files):
        target_pdf = pdf_files[int(choice) - 1]
    elif choice and os.path.exists(choice):
        target_pdf = choice
    elif choice and os.path.exists(choice + ".pdf"):
        target_pdf = choice + ".pdf"
    else:
        target_pdf = pdf_files[0]

    print(f"\n✅ 已锁定目标文档：【{target_pdf}】")

    # 2. 解析 PDF 并切片
    chunks = parse_pdf_to_chunks(target_pdf)
    if not chunks:
        print("❌ 警告：该 PDF 未提取到有效文字（可能是纯图片扫描件），请更换文字版 PDF。")
        exit()

    # 3. 构建 BM25 索引
    retriever = FinancialRAGRetriever(chunks)
    print("⚡ [RAG 步骤 2] BM25 金融倒排索引构建完成！随时可以开始向财报提问。")

    # 针对财报通用的买方高频问题模板
    sample_questions = [
        "本报告期内公司的营业收入、净利润以及同比增速分别是多少？",
        "核心业务板块的经营亮点、用户规模或ARPU值表现如何？",
        "报告中披露了哪些主要财务数据变动原因、现金流情况或重要事项？"
    ]

    while True:
        print("\n" + "-" * 95)
        print(f"💡 当前正在审阅：【{target_pdf}】")
        print("   你可以直接输入任何问题，或输入数字 [1 / 2 / 3] 一键测试以下买方高频追问（输入 q 退出）：")
        for idx, q in enumerate(sample_questions, 1):
            print(f"   [{idx}] {q}")

        user_q = input("\n🎤 请输入你的财报追问 (1/2/3 或自定义问题，q 退出)：\n> ").strip()
        if user_q.lower() in ["q", "quit", "exit"]:
            print("👋 已退出 RAG 财报深读引擎。")
            break

        if user_q in ["1", "2", "3"]:
            user_q = sample_questions[int(user_q) - 1]
        elif not user_q:
            user_q = sample_questions[0]

        print(f"\n🔍 [RAG 步骤 3] 正在检索与【{user_q}】最匹配的财报原文段落...")
        top_chunks = retriever.retrieve(user_q, top_k=3)

        for i, c in enumerate(top_chunks, 1):
            preview = c["content"].replace("\n", " ")[:65]
            print(f"   🎯 命中 Top-{i} 原文 -> [来自 PDF 第 {c['page']} 页 | 匹配度得分: {c['score']}]: \"{preview}...\"")

        print("\n🧠 [RAG 步骤 4] 正在驱动大模型基于命中原文生成带页码溯源的专业解答...")
        answer, used_model = ask_rag_agent(user_q, top_chunks)

        print(f"\n✨ 回答生成完毕 (驱动模型: {used_model})：")
        print("=" * 95)
        print(answer)
        print("=" * 95)