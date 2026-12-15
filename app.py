import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from collections import Counter

st.set_page_config(page_title="Dining Philosophers Simulator", page_icon="🍽️", layout="wide")

STATE_COLORS = {"THINKING":"#8ecae6", "HUNGRY":"#ffb703", "EATING":"#2a9d8f", "BLOCKED":"#e76f51"}

def simulate(n=5, duration=300, seed=7, strategy="Naive (left-first)", think_min=3,
             think_max=9, eat_min=3, eat_max=7, simultaneous=False):
    """Discrete-time event simulation. Each philosopher is a concurrent process."""
    rng = np.random.default_rng(seed)
    states = ["THINKING"] * n
    forks = [None] * n  # fork i lies between philosopher i and (i+1) mod n
    held = [set() for _ in range(n)]
    meals = [0] * n
    wait_started = [None] * n
    wait_samples, events, snapshots, fork_snapshots = [], [], [], []
    eat_until = [0] * n
    think_until = [int(rng.integers(0, think_max + 1)) for _ in range(n)]
    admitted = set()
    max_admitted = max(1, n-1)
    tick_deadlock = None

    def log(t, p, event, detail=""):
        events.append({"time":t, "philosopher":p+1 if p is not None else "SYSTEM",
                       "event":event, "detail":detail})

    if simultaneous:
        for p in range(n):
            states[p] = "HUNGRY"
            think_until[p] = 0
            wait_started[p] = 0
            log(0, p, "BECAME_HUNGRY", "Synchronized start experiment")

    for t in range(duration):
        # Finish meals and release all held forks.
        for p in range(n):
            if states[p] == "EATING" and t >= eat_until[p]:
                for f in list(held[p]):
                    forks[f] = None
                held[p].clear()
                if p in admitted: admitted.remove(p)
                states[p] = "THINKING"
                think_until[p] = t + int(rng.integers(think_min, think_max+1))
                log(t, p, "FINISHED_EATING", f"Meals completed: {meals[p]}")

        # Become hungry.
        for p in range(n):
            if states[p] == "THINKING" and t >= think_until[p]:
                states[p] = "HUNGRY"
                wait_started[p] = t
                log(t, p, "BECAME_HUNGRY")

        # Randomized scheduling order avoids a fixed philosopher priority.
        order = list(rng.permutation(n))
        for p in order:
            if states[p] != "HUNGRY":
                continue
            left, right = p, (p+1) % n
            if strategy == "Naive (left-first)":
                if left not in held[p] and forks[left] is None:
                    forks[left] = p; held[p].add(left)
                    log(t, p, "ACQUIRED_FORK", f"Fork {left+1} (left)")
                if right not in held[p] and forks[right] is None:
                    forks[right] = p; held[p].add(right)
                    log(t, p, "ACQUIRED_FORK", f"Fork {right+1} (right)")
                if len(held[p]) == 2:
                    states[p] = "EATING"
                    meals[p] += 1
                    eat_until[p] = t + max(1, int(rng.integers(eat_min, eat_max+1)))
                    wait_samples.append({"philosopher":p+1, "wait":t-wait_started[p]})
                    log(t, p, "STARTED_EATING")
            elif strategy == "Resource ordering":
                needed = sorted([left, right])
                if all(forks[f] in (None, p) for f in needed):
                    for f in needed:
                        if f not in held[p]:
                            forks[f] = p; held[p].add(f)
                            log(t, p, "ACQUIRED_FORK", f"Fork {f+1} (global order)")
                    states[p] = "EATING"; meals[p] += 1
                    eat_until[p] = t + max(1, int(rng.integers(eat_min, eat_max+1)))
                    wait_samples.append({"philosopher":p+1, "wait":t-wait_started[p]})
                    log(t, p, "STARTED_EATING")
            elif strategy == "Waiter / arbitrator":
                if forks[left] is None and forks[right] is None:
                    forks[left] = p; forks[right] = p
                    held[p] = {left, right}
                    states[p] = "EATING"; meals[p] += 1
                    eat_until[p] = t + max(1, int(rng.integers(eat_min, eat_max+1)))
                    wait_samples.append({"philosopher":p+1, "wait":t-wait_started[p]})
                    log(t, p, "GRANTED_BOTH_FORKS")
                    log(t, p, "STARTED_EATING")
            elif strategy == "N-1 admission semaphore":
                if p not in admitted and len(admitted) >= max_admitted:
                    continue
                if p not in admitted:
                    admitted.add(p); log(t, p, "ENTERED_ROOM")
                if left not in held[p] and forks[left] is None:
                    forks[left] = p; held[p].add(left)
                    log(t, p, "ACQUIRED_FORK", f"Fork {left+1} (left)")
                if right not in held[p] and forks[right] is None:
                    forks[right] = p; held[p].add(right)
                    log(t, p, "ACQUIRED_FORK", f"Fork {right+1} (right)")
                if len(held[p]) == 2:
                    states[p] = "EATING"; meals[p] += 1
                    eat_until[p] = t + max(1, int(rng.integers(eat_min, eat_max+1)))
                    wait_samples.append({"philosopher":p+1, "wait":t-wait_started[p]})
                    log(t, p, "STARTED_EATING")

        # Deadlock: every philosopher hungry, each holds one fork, none can progress.
        if strategy == "Naive (left-first)" and all(s == "HUNGRY" for s in states):
            if all(len(held[p]) == 1 for p in range(n)) and all(len(h) == 0 for h in held) is False:
                if all(f is not None for f in forks):
                    tick_deadlock = t
                    log(t, None, "DEADLOCK_DETECTED", "Circular wait: every philosopher holds one fork")
        snapshots.append({"time":t, **{f"P{i+1}":states[i] for i in range(n)}})
        fork_snapshots.append({"time":t, **{f"F{i+1}":(forks[i]+1 if forks[i] is not None else 0) for i in range(n)}})
        if tick_deadlock is not None:
            # Continue recording the frozen deadlocked state for clear visualization.
            for future in range(t+1, duration):
                snapshots.append({"time":future, **{f"P{i+1}":states[i] for i in range(n)}})
                fork_snapshots.append({"time":future, **{f"F{i+1}":(forks[i]+1 if forks[i] is not None else 0) for i in range(n)}})
            break

    return {
        "states":pd.DataFrame(snapshots), "forks":pd.DataFrame(fork_snapshots),
        "events":pd.DataFrame(events), "waits":pd.DataFrame(wait_samples),
        "meals":meals, "deadlock_time":tick_deadlock, "forks_final":forks
    }

def jain_index(values):
    a = np.asarray(values, dtype=float)
    if len(a) == 0 or np.sum(a*a) == 0: return 0.0
    return float((a.sum()**2) / (len(a) * np.sum(a*a)))

st.title("🍽️ Dining Philosophers Problem — Operating Systems Simulator")
st.caption("An interactive discrete-event laboratory for process synchronization, mutual exclusion, deadlock, and starvation.")
with st.sidebar:
    st.header("Simulation controls")
    n = st.slider("Number of philosophers", 3, 10, 5)
    strategy = st.selectbox("Synchronization strategy", [
        "Naive (left-first)", "Resource ordering", "Waiter / arbitrator", "N-1 admission semaphore"])
    duration = st.slider("Simulation duration (ticks)", 50, 1000, 300, 25)
    seed = st.number_input("Random seed", min_value=0, max_value=999999, value=7, step=1)
    st.subheader("Timing parameters")
    think_min, think_max = st.slider("Thinking duration range", 1, 20, (3, 9))
    eat_min, eat_max = st.slider("Eating duration range", 1, 20, (3, 7))
    simultaneous = st.checkbox("Make all philosophers hungry at time zero", value=False,
        help="Useful for exposing the circular-wait deadlock in the naive strategy.")
    run = st.button("▶ Run / rerun simulation", type="primary", use_container_width=True)

if "result" not in st.session_state or run:
    st.session_state.result = simulate(n, duration, seed, strategy, think_min, think_max,
                                       eat_min, eat_max, simultaneous)
    st.session_state.config = (n, duration, seed, strategy, think_min, think_max, eat_min, eat_max, simultaneous)
r = st.session_state.result
states_df, fork_df, events_df, waits_df = r["states"], r["forks"], r["events"], r["waits"]
meals = r["meals"]
total_meals = sum(meals)
active_ticks = (states_df.iloc[:,1:] == "EATING").sum().sum() if not states_df.empty else 0
utilization = active_ticks / (len(states_df) * n) if len(states_df) else 0
avg_wait = waits_df["wait"].mean() if not waits_df.empty else 0
deadlocked = r["deadlock_time"] is not None

if deadlocked:
    st.error(f"Deadlock detected at simulation tick {r['deadlock_time']}. No philosopher can proceed.")
else:
    st.success("No deadlock was detected in this run. This does not, by itself, prove starvation-freedom.")
k = st.columns(5)
k[0].metric("Meals completed", total_meals)
k[1].metric("Fork / eating utilization", f"{utilization:.1%}")
k[2].metric("Average wait", f"{avg_wait:.2f} ticks")
k[3].metric("Jain fairness index", f"{jain_index(meals):.3f}")
k[4].metric("Deadlock", "Yes" if deadlocked else "No")

tabs = st.tabs(["Overview", "Process timeline", "Forks & resources", "Fairness & performance",
                "Event log", "Concepts & lab exercises"])
with tabs[0]:
    st.subheader("Philosopher state heatmap")
    state_map = {"THINKING":0, "HUNGRY":1, "EATING":2}
    z = [[state_map.get(v,0) for v in states_df[c]] for c in states_df.columns[1:]]
    fig = go.Figure(go.Heatmap(z=z, x=states_df["time"], y=list(states_df.columns[1:]),
        zmin=0, zmax=2, colorscale=[[0,"#8ecae6"],[0.5,"#ffb703"],[1,"#2a9d8f"]],
        colorbar=dict(tickvals=[0,1,2], ticktext=["Thinking","Hungry","Eating"])))
    fig.update_layout(height=350, xaxis_title="Simulation time (ticks)", yaxis_title="Process")
    st.plotly_chart(fig, use_container_width=True)
    c1,c2 = st.columns(2)
    counts = states_df.iloc[:,1:].stack().value_counts().rename_axis("State").reset_index(name="Ticks")
    c1.plotly_chart(px.pie(counts, names="State", values="Ticks", hole=.45,
        title="Overall process-state distribution", color="State",
        color_discrete_map=STATE_COLORS), use_container_width=True)
    c2.plotly_chart(px.bar(pd.DataFrame({"Philosopher":[f"P{i+1}" for i in range(n)],"Meals":meals}),
        x="Philosopher", y="Meals", title="Meals completed by philosopher",
        color="Meals", color_continuous_scale="Teal"), use_container_width=True)
    st.subheader("Dining table schematic")
    angle = np.linspace(0, 2*np.pi, n, endpoint=False)
    xs, ys = np.cos(angle), np.sin(angle)
    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(x=xs, y=ys, mode="markers+text",
        text=[f"P{i+1}<br>{states_df.iloc[-1,i+1]}" for i in range(n)],
        textposition="middle center", marker=dict(size=62, color=[STATE_COLORS.get(states_df.iloc[-1,i+1],"#ccc") for i in range(n)],
        line=dict(width=2,color="white")), name="Philosophers"))
    for i in range(n):
        j=(i+1)%n
        fx,fy=(xs[i]+xs[j])/2,(ys[i]+ys[j])/2
        owner=r["forks_final"][i]
        fig2.add_trace(go.Scatter(x=[fx],y=[fy],mode="markers+text",
            text=[f"F{i+1}<br>{'free' if owner is None else 'P'+str(owner+1)}"],
            textposition="bottom center", marker=dict(size=18,symbol="square",
            color="#adb5bd" if owner is None else "#e76f51"), showlegend=False))
    fig2.update_layout(title="Circular table: philosopher states and fork ownership",
        height=470, showlegend=False, xaxis=dict(visible=False),yaxis=dict(visible=False),
        margin=dict(l=20,r=20,t=50,b=20))
    st.plotly_chart(fig2, use_container_width=True)

with tabs[1]:
    st.subheader("Gantt-style process execution timeline")
    timeline=[]
    for col in states_df.columns[1:]:
        vals=states_df[col].tolist()
        if not vals: continue
        start=0; current=vals[0]
        for idx in range(1,len(vals)+1):
            if idx==len(vals) or vals[idx]!=current:
                timeline.append({"Process":col,"Start":start,"Finish":idx,"State":current,
                                 "Duration":idx-start})
                if idx<len(vals): start=idx; current=vals[idx]
    if timeline:
        tl=pd.DataFrame(timeline)
        fig=px.timeline(tl,x_start="Start",x_end="Finish",y="Process",color="State",
            color_discrete_map=STATE_COLORS,title="Thinking / hungry / eating intervals")
        fig.update_layout(height=380,xaxis_title="Simulation time (ticks)")
        st.plotly_chart(fig,use_container_width=True)
    st.subheader("Number of philosophers in each state over time")
    long=states_df.melt(id_vars="time",var_name="Philosopher",value_name="State")
    aggregate=long.groupby(["time","State"]).size().reset_index(name="Count")
    st.plotly_chart(px.area(aggregate,x="time",y="Count",color="State",
        color_discrete_map=STATE_COLORS,title="Concurrent process-state counts"),use_container_width=True)
    st.subheader("Per-philosopher state occupancy")
    occupancy=[]
    for col in states_df.columns[1:]:
        for state in ["THINKING","HUNGRY","EATING"]:
            occupancy.append({"Philosopher":col,"State":state,
                              "Ticks":int((states_df[col]==state).sum())})
    st.plotly_chart(px.bar(pd.DataFrame(occupancy),x="Philosopher",y="Ticks",color="State",
        barmode="stack",color_discrete_map=STATE_COLORS,title="State occupancy by process"),
        use_container_width=True)

with tabs[2]:
    st.subheader("Fork allocation heatmap")
    alloc=fork_df.copy()
    # zero means free; positive values identify the owning philosopher
    fig=go.Figure(go.Heatmap(z=alloc.iloc[:,1:].T,
        x=alloc["time"],y=list(alloc.columns[1:]),colorscale="Viridis",
        colorbar=dict(title="Owner (0 = free)")))
    fig.update_layout(height=330,xaxis_title="Simulation time",yaxis_title="Fork")
    st.plotly_chart(fig,use_container_width=True)
    c1,c2=st.columns(2)
    fork_busy=(fork_df.iloc[:,1:]!=0).sum()
    c1.plotly_chart(px.bar(x=fork_busy.index,y=fork_busy.values,labels={"x":"Fork","y":"Busy ticks"},
        title="Fork busy time"),use_container_width=True)
    c2.plotly_chart(px.histogram(fork_busy.reset_index(name="Busy ticks"),x="Busy ticks",
        title="Distribution of fork busy time"),use_container_width=True)
    st.info("Fork labels are ownership identifiers: 0 means free; values 1…N identify the philosopher holding that fork.")

with tabs[3]:
    st.subheader("Waiting time and fairness")
    per_wait=waits_df.groupby("philosopher")["wait"].agg(["count","mean","max"]).reset_index() if not waits_df.empty else pd.DataFrame(columns=["philosopher","count","mean","max"])
    c1,c2=st.columns(2)
    if not per_wait.empty:
        c1.plotly_chart(px.bar(per_wait,x="philosopher",y="mean",title="Mean wait per successful meal",
            labels={"philosopher":"Philosopher","mean":"Mean wait (ticks)"}),use_container_width=True)
        c2.plotly_chart(px.box(waits_df,x="philosopher",y="wait",title="Waiting-time distribution",
            labels={"philosopher":"Philosopher","wait":"Wait (ticks)"}),use_container_width=True)
    else:
        c1.info("No meal-start observations were recorded.")
        c2.info("Waiting-time distribution is unavailable for this run.")
    perf=pd.DataFrame({"Philosopher":[f"P{i+1}" for i in range(n)],"Meals":meals})
    perf["Meal share"]=perf["Meals"]/max(1,total_meals)
    perf["Cumulative meals"]=perf["Meals"].cumsum()
    st.plotly_chart(px.bar(perf,x="Philosopher",y="Meal share",title="Meal share by philosopher"),use_container_width=True)
    st.plotly_chart(px.line(perf,x="Philosopher",y="Cumulative meals",markers=True,
        title="Cumulative meals across philosopher index"),use_container_width=True)
    st.dataframe(perf, use_container_width=True, hide_index=True)
    st.caption("Jain's index is computed from completed meal counts. It measures outcome balance, not a formal proof of starvation-freedom.")

with tabs[4]:
    st.subheader("Chronological event log")
    if not events_df.empty:
        event_filter=st.multiselect("Filter event types",sorted(events_df["event"].unique()),
                                    default=sorted(events_df["event"].unique()))
        view=events_df[events_df["event"].isin(event_filter)]
        st.dataframe(view,use_container_width=True,hide_index=True)
        st.download_button("Download event log (CSV)",events_df.to_csv(index=False).encode("utf-8"),
            "dining_philosophers_events.csv","text/csv")
    else:
        st.info("No events were recorded.")
    st.download_button("Download philosopher states (CSV)",states_df.to_csv(index=False).encode("utf-8"),
        "philosopher_states.csv","text/csv")
    st.download_button("Download fork ownership (CSV)",fork_df.to_csv(index=False).encode("utf-8"),
        "fork_ownership.csv","text/csv")

with tabs[5]:
    st.subheader("Operating-systems concepts")
    st.markdown("""
**The problem.** N philosophers alternate between thinking and eating. One fork is placed between each adjacent pair.
A philosopher needs both neighboring forks to eat. Forks are mutually exclusive resources.

**Four Coffman conditions for deadlock**
1. **Mutual exclusion:** a fork can be held by only one philosopher at a time.
2. **Hold and wait:** a philosopher may hold one fork while waiting for the other.
3. **No preemption:** a held fork is not forcibly taken away.
4. **Circular wait:** each philosopher waits for a fork held by the next philosopher.

All four conditions are necessary for the classical deadlock characterization. Breaking at least one prevents this form of deadlock.
""")
    st.markdown("""
**Strategies compared**
- **Naive left-first:** each philosopher picks up the left fork and then waits for the right. A simultaneous start can create a circular wait.
- **Resource ordering:** all processes acquire resources in a single global order (lower fork ID first), preventing cycles in the resource-allocation graph.
- **Waiter / arbitrator:** a central controller grants both forks atomically only when both are available. This prevents hold-and-wait.
- **N−1 semaphore:** at most N−1 philosophers enter the fork-acquisition room at once, breaking the possibility that all N hold one fork simultaneously.
""")
    st.warning("This is a teaching simulator, not a real threaded operating-system implementation. Its discrete ticks and randomized scheduling are an abstraction. The N−1 and waiter policies prevent the modeled deadlock, but starvation-freedom depends on scheduling fairness and is not guaranteed by every policy.")
    st.markdown("**Suggested lab experiments**")
    st.markdown("""
1. Select the naive strategy and enable simultaneous hunger. Observe the deadlock and identify the four Coffman conditions.
2. Keep all philosophers hungry but switch to resource ordering. Compare progress and throughput.
3. Compare waiter and N−1 policies over several random seeds. Record meals, mean wait, and Jain fairness.
4. Increase eating duration. Observe how resource occupancy and queueing change.
5. Increase the number of philosophers. Compare throughput and per-process waiting-time dispersion.
6. Export CSV logs and create your own analysis of starvation risk and utilization.
""")

st.divider()
st.caption("Simulation note: each tick processes meal completion, hunger transitions, and then a randomized scheduling pass. Re-run with the same seed to reproduce a run.")
