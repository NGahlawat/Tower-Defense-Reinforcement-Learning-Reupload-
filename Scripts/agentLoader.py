import importlib

#Takes agent input to return the correct agent class object
def load_agent(agentName):
    try:
        module_name = '_'.join(word.lower() for word in agentName.split('Agent')).rstrip('_') + '_agent'
        module = importlib.import_module(module_name)
        agent = getattr(module, agentName)
        return agent
    except (ImportError, AttributeError) as e:
        raise ValueError(f"Failed to load agent: {agentName}. Error: {str(e)}")