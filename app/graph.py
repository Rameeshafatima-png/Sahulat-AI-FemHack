"""LangGraph routing layer. A deterministic safety-first router keeps core flows testable offline."""
from typing import TypedDict

try:
    from langgraph.graph import StateGraph, END
    LANGGRAPH_AVAILABLE = True
except Exception:
    StateGraph = None
    END = None
    LANGGRAPH_AVAILABLE = False

class RouteState(TypedDict, total=False):
    message: str
    route: str
    specialist: str

def _classify(text: str) -> str:
    q=text.lower()
    if any(x in q for x in ['refund','policy','cancel','reschedule','support','deducted','verified']): return 'policy'
    if any(x in q for x in ['pay','wallet','charge']): return 'payment'
    if any(x in q for x in ['doctor','gp','physio','dental','dentist','lab test']): return 'health'
    if any(x in q for x in ['plumber','electrician','cleaning','ac repair','carpenter','pest control']): return 'home'
    return 'general'

def build_router():
    if not LANGGRAPH_AVAILABLE: return None
    graph=StateGraph(RouteState)
    def orchestrator(state): return {'route':_classify(state.get('message',''))}
    def home(state): return {'specialist':'Home Services Agent'}
    def health(state): return {'specialist':'Health Appointments Agent'}
    def policy(state): return {'specialist':'Policy & Support Agent'}
    def payment(state): return {'specialist':'Wallet Safety Agent'}
    def general(state): return {'specialist':'Sahulat Orchestrator'}
    graph.add_node('orchestrator',orchestrator)
    graph.add_node('home',home); graph.add_node('health',health); graph.add_node('policy',policy); graph.add_node('payment',payment); graph.add_node('general',general)
    graph.set_entry_point('orchestrator')
    graph.add_conditional_edges('orchestrator',lambda s:s.get('route','general'),{'home':'home','health':'health','policy':'policy','payment':'payment','general':'general'})
    for node in ['home','health','policy','payment','general']: graph.add_edge(node,END)
    return graph.compile()

_ROUTER=build_router()
def route_message(message: str) -> dict:
    if _ROUTER:
        return _ROUTER.invoke({'message':message})
    route=_classify(message)
    names={'home':'Home Services Agent','health':'Health Appointments Agent','policy':'Policy & Support Agent','payment':'Wallet Safety Agent','general':'Sahulat Orchestrator'}
    return {'route':route,'specialist':names[route]}
