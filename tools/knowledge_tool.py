from langchain_core.tools import tool


def create_knowledge_tool(query_engine):
    """Wrap the LlamaIndex query engine as a LangChain tool (lab13 pattern)."""

    @tool
    def query_afyaplus_knowledge_vault(user_search_query: str) -> str:
        """Queries the AfyaPlus operational guidelines knowledge base.

        Use this tool for insurance verification rules, clinical routing policy,
        compliance requirements, and internal AfyaPlus operational questions.
        """
        try:
            response = query_engine.query(user_search_query)
            return str(response)
        except Exception as error:
            return f"Knowledge retrieval failed: {error}"

    return query_afyaplus_knowledge_vault
