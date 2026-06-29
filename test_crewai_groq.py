import os
from crewai import Agent, Task, Crew, Process

os.environ["OPENAI_API_KEY"] = "NA"

agent = Agent(
    role="Tester",
    goal="Reply with exactly: GROQ OK",
    backstory="You are a test agent.",
    llm="groq/openai/gpt-oss-20b",
    verbose=False,
)

task = Task(
    description="Reply with exactly: GROQ OK",
    expected_output="GROQ OK",
    agent=agent,
)

crew = Crew(agents=[agent], tasks=[task], process=Process.sequential)
result = crew.kickoff()
print(result)