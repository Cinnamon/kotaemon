from unittest.mock import patch

import pytest
from openai.types.chat.chat_completion import ChatCompletion

from kotaemon.base import Document, LLMInterface
from kotaemon.indices.rankings import LLMReranking, LLMTrulensScoring
from kotaemon.llms import AzureChatOpenAI, BaseLLM

_openai_chat_completion_responses = [
    ChatCompletion.parse_obj(
        {
            "id": "chatcmpl-7qyuw6Q1CFCpcKsMdFkmUPUa7JP2x",
            "object": "chat.completion",
            "created": 1692338378,
            "model": "gpt-35-turbo",
            "system_fingerprint": None,
            "choices": [
                {
                    "index": 0,
                    "finish_reason": "stop",
                    "message": {
                        "role": "assistant",
                        "content": text,
                        "function_call": None,
                        "tool_calls": None,
                    },
                    "logprobs": None,
                }
            ],
            "usage": {"completion_tokens": 9, "prompt_tokens": 10, "total_tokens": 19},
        }
    )
    for text in [
        "YES",
        "NO",
        "YES",
    ]
]


@pytest.fixture
def llm():
    return AzureChatOpenAI(
        api_key="dummy",
        api_version="2024-05-01-preview",
        azure_deployment="gpt-4o",
        azure_endpoint="https://test.openai.azure.com/",
    )


@patch(
    "openai.resources.chat.completions.Completions.create",
    side_effect=_openai_chat_completion_responses,
)
def test_reranking(openai_completion, llm):
    documents = [Document(text=f"test {idx}") for idx in range(3)]
    query = "test query"

    reranker = LLMReranking(llm=llm, concurrent=False)
    rerank_docs = reranker(documents, query=query)

    assert len(rerank_docs) == 2


class PassageScoringLLM(BaseLLM):
    def invoke(self, messages):
        score = "9" if "best passage" in messages[-1].text else "5"
        return LLMInterface(text=score)


@pytest.mark.parametrize("concurrent", [False, True])
def test_trulens_reranking_preserves_retrieval_order_on_ties(concurrent):
    passages = ["echo passage", "charlie passage", "alpha passage"]
    documents = [Document(text=passage) for passage in passages]
    reranker = LLMTrulensScoring(llm=PassageScoringLLM(), concurrent=concurrent)

    result = reranker(documents, query="test query")

    assert [doc.text for doc in result] == passages
    assert [doc.metadata["llm_trulens_score"] for doc in result] == [0.5, 0.5, 0.5]


def test_trulens_reranking_prioritizes_higher_scores_before_ties():
    passages = ["echo passage", "best passage", "alpha passage"]
    documents = [Document(text=passage) for passage in passages]
    reranker = LLMTrulensScoring(llm=PassageScoringLLM(), concurrent=False)

    result = reranker(documents, query="test query")

    assert [doc.text for doc in result] == [
        "best passage",
        "echo passage",
        "alpha passage",
    ]
    assert [doc.metadata["llm_trulens_score"] for doc in result] == [0.9, 0.5, 0.5]
