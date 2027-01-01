import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from google.genai import types
from src.idolmcp.core.llm import LLMService, LLMConfig, LLMProvider

@pytest.fixture
def llm_config():
    return LLMConfig(
        provider=LLMProvider.GEMINI,
        api_key="test_api_key",
        model_name="gemini-pro",
        temperature=0.7,
        max_tokens=1000
    )

@pytest.fixture
def llm_service(llm_config):
    with patch('src.idolmcp.core.llm.genai.Client') as mock_client:
        mock_client.return_value.aio.models.generate_content = AsyncMock()
        service = LLMService(llm_config)
        mock_client.assert_called_once_with(api_key=llm_config.api_key)
        yield service

@pytest.mark.asyncio
async def test_generate_response(llm_service):
    test_prompt = "Hello, how are you?"
    expected_response = "I'm doing well, thank you!"
    
    generate = llm_service.client.aio.models.generate_content
    generate.return_value = MagicMock(text=expected_response)
    
    response = await llm_service.generate_response(test_prompt)
    assert response == expected_response
    
    generate.assert_called_once()
    kwargs = generate.call_args.kwargs
    assert kwargs["model"] == llm_service.config.model_name
    assert kwargs["contents"] == llm_service.format_prompt(test_prompt)
    assert isinstance(kwargs["config"], types.GenerateContentConfig)
    assert kwargs["config"].temperature == llm_service.config.temperature
    assert kwargs["config"].max_output_tokens == llm_service.config.max_tokens

def test_format_prompt(llm_service):
    user_message = "What's your favorite color?"
    context = {"previous_topic": "colors"}
    style = {"tone": "friendly"}
    
    prompt = llm_service.format_prompt(user_message, context, style)
    
    assert "Context: {'previous_topic': 'colors'}" in prompt
    assert "Style: {'tone': 'friendly'}" in prompt
    assert f"User: {user_message}" in prompt
    assert "Assistant:" in prompt

@pytest.mark.asyncio
async def test_generate_response_error_handling(llm_service):
    test_prompt = "Hello"
    error_message = "API Error"
    
    llm_service.client.aio.models.generate_content.side_effect = Exception(error_message)
    
    with pytest.raises(Exception) as exc_info:
        await llm_service.generate_response(test_prompt)
    
    assert str(exc_info.value) == f"Error generating response: {error_message}" 