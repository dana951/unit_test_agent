from typing import Any

from agents import AgentHooks, RunContextWrapper, Agent, ModelResponse, Usage
from agents.usage import RequestUsage

from ..logger import get_logger
from ..utils import to_pretty_json



class Tokenizer(AgentHooks):
    """Calculate token usage."""
    
    def __init__(self):
        """Initialize with an empty Usage object."""
        self.usage = Usage()
        self.logger = get_logger(__name__)
    
    async def on_llm_end(self, context: RunContextWrapper[Any], agent: Agent[Any], response: ModelResponse) -> None:
        """
        Hook triggered after EVERY individual LLM call.
        We use response.usage (atomic) instead of context.usage (cumulative)
        to prevent double-counting.
        """
        response_usage = response.usage
        if response_usage:
            self.usage.add(response_usage)
            self.logger.info(f"[Tokenizer]: Token Usage For Agent: {agent.name}\n"
                            f"{to_pretty_json(self._extract_token_usage_info(response_usage))}")
    

    @staticmethod
    def _extract_token_usage_info(usage: Usage | RequestUsage) -> dict:
        """
        Extract token usage information from a Usage object.

        Returns:
            Dictionary containing token usage information
        """
        usage_info = {
            'total_tokens': usage.total_tokens,
            'input_tokens': usage.input_tokens,
            'output_tokens': usage.output_tokens,
            'cached_tokens': usage.input_tokens_details.cached_tokens if usage.input_tokens_details else 0,
            'reasoning_tokens': usage.output_tokens_details.reasoning_tokens if usage.output_tokens_details else 0
        }
        # RequestUsage has no requests field, so we need to add it manually
        if isinstance(usage, Usage):
            usage_info['requests'] = usage.requests
        return usage_info


    def log_tokens_per_request_usage(self) -> None:
        """
        Log detailed per-request token usage for visibility into every LLM call.
        This is called after finishing all API calls for All Agents.
        """
        if self.usage.request_usage_entries:
            for idx, req_usage in enumerate[RequestUsage](self.usage.request_usage_entries, start=1):
                usage = self._extract_token_usage_info(req_usage)
                self.logger.info(
                    f'[Tokenizer][Request {idx}]\n{to_pretty_json(usage)}'
                )

    def usage_reset(self) -> None:
        """
        Reset the token usage accumulator.
        """
        self.logger.info('[Tokenizer] Resetting Token Usage')
        self.usage = Usage()

    def get_aggregated_token_usage_info(self) -> dict:
        """
        Get aggregated token usage information.
        """
        aggregated_token_usage_info = self._extract_token_usage_info(self.usage)
        self.logger.info(f"[Tokenizer] Total Aggregated Token Usage (for ALL Agents):\n"\
                         f"{to_pretty_json(aggregated_token_usage_info)}")
        return aggregated_token_usage_info
