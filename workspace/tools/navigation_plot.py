#!/usr/bin/env python3
"""One-shot Nav2 teaching demo: record real ROS messages, then export offline HTML.

Run only in the RC1 ideal-localization simulation. No velocity/TF publishers.
Rendering uses only the Python standard library; ROS imports are runtime-only.
"""
import argparse
import csv
from datetime import datetime, timezone
import html
import json
import math
from pathlib import Path
import signal
import time

GOAL = (5.0, 3.0)
XY_TOL = 0.10
YAW_TOL = math.radians(5)


def length(points):
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def yaw(q):
    return math.atan2(2 * (q.w*q.z + q.x*q.y), 1 - 2*(q.y*q.y + q.z*q.z))


def identity_rotation(q):
    return finite(q.x, q.y, q.z, q.w) and max(abs(q.x), abs(q.y), abs(q.z), abs(abs(q.w)-1)) < 1e-6


def finite(*values):
    return all(math.isfinite(v) for v in values)


def stopped(row):
    return abs(row[4]) <= .001 and abs(row[5]) <= .001


def at_origin(row):
    return math.hypot(row[1], row[2]) <= .02 and abs(row[3]) <= .05 and stopped(row)


def make_map(msg):
    info = msg.info
    p = info.origin.position
    if (msg.header.frame_id != 'map' or not identity_rotation(info.origin.orientation)
            or not finite(p.x, p.y, p.z, info.resolution) or abs(p.z) > 1e-6
            or not 0 < info.resolution or not 0 < info.width * info.height <= 1000000
            or len(msg.data) != info.width * info.height):
        raise ValueError('Unsupported map: expected finite axis-aligned map frame grid')
    return {'width': info.width, 'height': info.height, 'resolution': info.resolution,
            'origin': [p.x, p.y], 'cells': list(msg.data)}


def write_dashboard(out, grid, plan, rows, result):
    """Render the captured map, initial plan and measured odometry. No fake data."""
    esc = html.escape
    actual = [(r[1], r[2]) for r in rows]
    final = rows[-1] if rows else None
    metrics = dict(result)
    metrics.update(map_captured=grid is not None, odom_samples=len(rows), initial_plan_points=len(plan),
                   planned_distance_m=round(length(plan), 4) if len(plan) > 1 else None,
                   actual_distance_m=round(length(actual), 4) if len(actual) > 1 else None,
                   final_x_m=final[1] if final else None, final_y_m=final[2] if final else None,
                   final_yaw_deg=math.degrees(final[3]) if final else None,
                   position_error_m=math.hypot(final[1]-GOAL[0], final[2]-GOAL[1]) if final else None,
                   max_odom_stamp_gap_s=max(((b[6]-a[6])/1e9 for a,b in zip(rows,rows[1:])),default=None),
                   observed_duration_s=rows[-1][0]-rows[0][0] if len(rows)>1 else None)
    with (out/'navigation_trajectory.csv').open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['receive_elapsed_s','x_m','y_m','yaw_rad','linear_mps','angular_rps','odom_stamp_ns'])
        writer.writerows(rows)
    with (out/'navigation_plan.csv').open('w', newline='') as f:
        writer = csv.writer(f); writer.writerow(['x_m','y_m']); writer.writerows(plan)
    (out/'navigation_summary.json').write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    if grid is not None:
        (out/'navigation_map.json').write_text(json.dumps(grid, separators=(',',':'))+'\n', encoding='utf-8')
    svg = ['<svg viewBox="0 0 760 760" role="img" aria-label="Captured map and navigation paths">',
           '<rect width="760" height="760" fill="#fff"/>']
    if grid is not None:
        w,h,res = grid['width'],grid['height'],grid['resolution']
        ox,oy = grid['origin']; scale=650/max(w*res,h*res)
        left,top=62,32; pw,ph=w*res*scale,h*res*scale
        def xy(x,y): return left+(x-ox)*scale,top+ph-(y-oy)*scale
        svg.append(f'<rect x="{left}" y="{top}" width="{pw:.3f}" height="{ph:.3f}" fill="#f1f5f9"/>')
        # OccupancyGrid rows run bottom to top. Draw equal-color horizontal runs.
        cells=grid['cells']; cell=res*scale
        for j in range(h):
            i=0
            while i<w:
                value=cells[j*w+i]; k=i+1
                while k<w and cells[j*w+k]==value: k+=1
                if value != 0:
                    color='#94a3b8' if value<0 else ('#334155' if value>=65 else '#cbd5e1')
                    svg.append(f'<rect x="{left+i*cell:.3f}" y="{top+(h-j-1)*cell:.3f}" width="{(k-i)*cell:.3f}" height="{cell:.3f}" fill="{color}"/>')
                i=k
        for x in range(math.ceil(ox),math.floor(ox+w*res)+1):
            px,_=xy(x,oy); svg.append(f'<path d="M{px:.3f} {top}v{ph:.3f}" stroke="#94a3b8" stroke-opacity=".35"/><text x="{px:.3f}" y="{top+ph+19:.3f}" text-anchor="middle">{x}</text>')
        for y in range(math.ceil(oy),math.floor(oy+h*res)+1):
            _,py=xy(ox,y); svg.append(f'<path d="M{left} {py:.3f}h{pw:.3f}" stroke="#94a3b8" stroke-opacity=".35"/><text x="{left-10}" y="{py+4:.3f}" text-anchor="end">{y}</text>')
        svg.append(f'<rect x="{left}" y="{top}" width="{pw:.3f}" height="{ph:.3f}" fill="none" stroke="#64748b"/>')
        def poly(points,color,dash=''):
            if len(points)>1:
                pts=' '.join(f'{x:.3f},{y:.3f}' for x,y in (xy(*p) for p in points))
                svg.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="3" stroke-linejoin="round" stroke-dasharray="{dash}"/>')
        poly(plan,'#059669','7 4'); poly(actual,'#2563eb')
        def marker(p,color,label,dx=10,dy=-9):
            x,y=xy(*p); svg.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="5" fill="{color}" stroke="white"/><text x="{x+dx:.3f}" y="{y+dy:.3f}" fill="{color}">{esc(label)}</text>')
        if actual: marker(actual[0],'#2563eb','Start',10,18)
        marker(GOAL,'#dc2626','Goal',10,-13)
        if actual: marker(actual[-1],'#2563eb','End',10,15)
        svg.append(f'<text x="{left+pw/2:.3f}" y="{top+ph+44:.3f}" text-anchor="middle">X (m), map frame</text><text transform="translate(17 {top+ph/2:.3f}) rotate(-90)" text-anchor="middle">Y (m)</text>')
    else:
        svg.append('<text x="380" y="360" text-anchor="middle">Map not captured — no spatial overlay available</text>')
    svg.append('</svg>')
    def metric(value):
        if value is None: return 'Not available'
        return f'{value:.4f}' if isinstance(value,float) else str(value)
    table=''.join(f'<tr><th>{esc(k.replace("_"," "))}</th><td>{esc(metric(v))}</td></tr>' for k,v in metrics.items())
    outcome='PASS' if result.get('demo_pass') else 'INCOMPLETE / FAIL'
    body=f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RoboYard Navigation Dashboard</title>
<style>body{{font:15px system-ui,sans-serif;background:#f1f5f9;color:#172033;margin:0}}main{{max-width:1200px;margin:auto;padding:24px}}h1{{margin:0 0 8px}}.grid{{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:18px}}section{{background:white;border:1px solid #cbd5e1;border-radius:12px;padding:16px}}svg{{width:100%;height:auto;font:12px system-ui,sans-serif}}table{{width:100%;border-collapse:collapse;overflow-wrap:anywhere}}th,td{{padding:7px;text-align:left;border-bottom:1px solid #e2e8f0}}th{{font-weight:500}}.legend{{font-size:14px}}@media(max-width:850px){{.grid{{grid-template-columns:1fr}}}}</style>
<main><h1>RoboYard Navigation Dashboard</h1><p>One-shot recorded simulation &middot; {esc(outcome)} &middot; {esc(str(result.get('utc','')))}</p><div class="grid"><section><h2>Map and trajectory</h2>{''.join(svg)}<p class="legend"><span style="color:#059669">&#9644; Initial observed /plan</span> &nbsp; <span style="color:#2563eb">&#9644; /odom trajectory</span> &nbsp; <span style="color:#dc2626">&#9679; Goal</span></p><p>Initial plan is the first qualifying plan observed after goal dispatch; later replans may differ. Odometry is overlaid only in the RC1 ideal identity map-to-odom simulation.</p></section><section><h2>Recorded result</h2><table>{table}</table><p>Single demonstration, not the ten-case navigation regression. No physical collision or real localization claim. Blank/missing data are not fabricated.</p><p><a href="navigation_trajectory.csv">Trajectory CSV</a> &middot; <a href="navigation_plan.csv">Plan CSV</a> &middot; <a href="navigation_result.log">Run log</a> &middot; <a href="navigation_summary.json">JSON summary</a></p></section></div></main></html>'''
    (out/'navigation_dashboard.html').write_text(body, encoding='utf-8')
    return metrics


def run_navigation(out, log):
    import rclpy
    from rclpy.node import Node
    from rclpy.action import ActionClient
    from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
    from rclpy.signals import SignalHandlerOptions
    from action_msgs.msg import GoalStatus, GoalStatusArray
    from nav2_msgs.action import NavigateToPose
    from nav_msgs.msg import OccupancyGrid, Odometry, Path as NavPath
    from tf2_msgs.msg import TFMessage

    result={'utc':datetime.now(timezone.utc).isoformat(),'action_status':'NOT_SENT',
            'nav2_error_code':None,'demo_pass':False,'detail':'Not started'}
    grid=None; rows=[]; plan=[]; handle=None; future=None; terminal=False
    interrupt=False
    def on_signal(_sig,_frame):
        nonlocal interrupt
        interrupt=True
    old_int=signal.signal(signal.SIGINT,on_signal)
    old_term=signal.signal(signal.SIGTERM,on_signal)
    node=None
    rclpy.init(args=[],signal_handler_options=SignalHandlerOptions.NO)
    try:
        node=Node('roboyard_navigation_plot')
        transient=QoSProfile(depth=10,reliability=ReliabilityPolicy.RELIABLE,durability=DurabilityPolicy.TRANSIENT_LOCAL)
        latest=None; latest_at=0.; static_identity=False; data_error=None; active_goal=False
        recording=False; start=0.; goal_stamp=None; stationary_since=None
        def map_cb(msg):
            nonlocal grid,data_error
            try:
                new_grid=make_map(msg)
                if grid is not None and recording and new_grid != grid:
                    data_error='Map changed during the demonstration'
                else: grid=new_grid
            except ValueError as e: data_error=str(e)
        def tf_cb(msg):
            nonlocal static_identity,data_error
            for tf in msg.transforms:
                if tf.header.frame_id=='map' and tf.child_frame_id=='odom':
                    t=tf.transform.translation
                    static_identity=(finite(t.x,t.y,t.z) and max(abs(t.x),abs(t.y),abs(t.z))<1e-6 and identity_rotation(tf.transform.rotation))
                    if not static_identity: data_error='map -> odom is not the expected identity transform'
        def odom_cb(msg):
            nonlocal latest,latest_at,data_error
            if msg.header.frame_id!='odom' or msg.child_frame_id!='base_link':
                data_error='Unexpected odometry frames'; return
            p=msg.pose.pose.position; q=msg.pose.pose.orientation; t=msg.twist.twist
            if not finite(p.x,p.y,q.x,q.y,q.z,q.w,t.linear.x,t.angular.z):
                data_error='Non-finite odometry'; return
            now=time.monotonic(); stamp=msg.header.stamp.sec*1000000000+msg.header.stamp.nanosec
            latest=(max(0.,now-start) if recording else 0.,p.x,p.y,yaw(q),t.linear.x,t.angular.z,stamp)
            latest_at=now
            if recording and not data_error:
                if rows and stamp<=rows[-1][6]:
                    data_error='Non-increasing odometry timestamps'; return
                rows.append(latest)
        def plan_cb(msg):
            nonlocal plan
            if not recording or plan or goal_stamp is None or msg.header.frame_id!='map': return
            stamp=msg.header.stamp.sec*1000000000+msg.header.stamp.nanosec
            if stamp<goal_stamp: return
            points=[(p.pose.position.x,p.pose.position.y) for p in msg.poses]
            if len(points)>=2 and all(finite(*p) for p in points): plan=points
        def status_cb(msg):
            nonlocal active_goal
            active_goal=any(s.status in (GoalStatus.STATUS_ACCEPTED, GoalStatus.STATUS_EXECUTING, GoalStatus.STATUS_CANCELING) for s in msg.status_list)
        node.create_subscription(GoalStatusArray,'/navigate_to_pose/_action/status',status_cb,transient)
        node.create_subscription(OccupancyGrid,'/map',map_cb,transient)
        node.create_subscription(TFMessage,'/tf_static',tf_cb,transient)
        node.create_subscription(Odometry,'/odom',odom_cb,10)
        node.create_subscription(NavPath,'/plan',plan_cb,10)
        client=ActionClient(node,NavigateToPose,'/navigate_to_pose')
        def spin():
            if interrupt: raise RuntimeError('Interrupted; cancellation attempted if goal accepted')
            if data_error: raise RuntimeError(data_error)
            rclpy.spin_once(node,timeout_sec=.05)
        def wait_for(predicate,seconds,message):
            deadline=time.monotonic()+seconds
            while not predicate():
                if time.monotonic()>=deadline: raise RuntimeError(message)
                spin()
        log('Waiting for map, identity TF, fresh stationary origin and Nav2 action server...')
        def ready():
            nonlocal stationary_since
            now=time.monotonic()
            if latest is not None and now-latest_at<=.5 and at_origin(latest):
                if stationary_since is None: stationary_since=now
            else: stationary_since=None
            return grid is not None and static_identity and not active_goal and client.server_is_ready() and stationary_since is not None and now-stationary_since>=.5
        wait_for(ready,15,'Preflight failed: reset lab to origin; check map, TF, odom and action server')
        if data_error or interrupt or active_goal: raise RuntimeError(data_error or 'Interrupted or another goal is active')
        goal=NavigateToPose.Goal(); goal.pose.header.frame_id='map'; goal.pose.header.stamp=node.get_clock().now().to_msg()
        goal.pose.pose.position.x=GOAL[0]; goal.pose.pose.position.y=GOAL[1]; goal.pose.pose.orientation.w=1.
        goal_stamp=goal.pose.header.stamp.sec*1000000000+goal.pose.header.stamp.nanosec
        start=time.monotonic(); recording=True
        rows.append((0.,*latest[1:]))
        log('Sending one NavigateToPose goal (5.0, 3.0), yaw=0')
        result['action_status']='GOAL_SENT'
        future=client.send_goal_async(goal)
        wait_for(future.done,10,'Goal acceptance timed out; goal state may be unknown')
        handle=future.result()
        if handle is None or not handle.accepted:
            result['action_status']='REJECTED'; terminal=True; raise RuntimeError('Goal rejected')
        log('Goal accepted; recording /plan and /odom ...')
        rf=handle.get_result_async()
        wait_for(rf.done,180,'Navigation result timed out')
        response=rf.result(); terminal=True
        code=response.status; names={GoalStatus.STATUS_SUCCEEDED:'SUCCEEDED',GoalStatus.STATUS_ABORTED:'ABORTED',GoalStatus.STATUS_CANCELED:'CANCELED'}
        result['action_status']=names.get(code,f'STATUS_{code}')
        result['nav2_error_code']=int(response.result.error_code)
        log(f"Action: {result['action_status']}; Nav2 error_code={result['nav2_error_code']}")
        # Capture one second of stationary odometry after the terminal result.
        stationary_since=None
        def settled():
            nonlocal stationary_since
            now=time.monotonic()
            if latest is not None and now-latest_at<=.5 and stopped(latest):
                if stationary_since is None: stationary_since=now
            else: stationary_since=None
            return stationary_since is not None and now-stationary_since>=1.
        wait_for(settled,5,'Final odometry did not settle')
        recording=False
        if data_error or interrupt: raise RuntimeError(data_error or 'Interrupted')
        final=rows[-1]; poserr=math.hypot(final[1]-GOAL[0],final[2]-GOAL[1]); yawerr=abs(final[3])
        gap=max(((b[6]-a[6])/1e9 for a,b in zip(rows,rows[1:])),default=math.inf)
        checks={'action_success': code==GoalStatus.STATUS_SUCCEEDED and result['nav2_error_code']==0,
                'plan_captured':len(plan)>=2,'odom_captured':len(rows)>=10,
                'position_within_tolerance':poserr<=XY_TOL,'yaw_within_tolerance':yawerr<=YAW_TOL,
                'stopped':stopped(final),'odom_continuity':gap<=.15}
        result.update(checks); result['demo_pass']=all(checks.values()); result['detail']='Single navigation and capture checks passed' if result['demo_pass'] else 'One or more single-demo checks failed'
        for k,v in checks.items(): log(f'{k}: {"PASS" if v else "FAIL"}')
    except Exception as e:
        result['detail']=str(e); log('ERROR: '+str(e))
        recording=False
        if future is not None and not terminal and node is not None:
            # Best effort cancellation, including acceptance arriving late. Do not send velocity commands.
            try:
                deadline=time.monotonic()+3
                while handle is None and not future.done() and time.monotonic()<deadline:
                    rclpy.spin_once(node,timeout_sec=.05)
                if handle is None and future.done(): handle=future.result()
                if handle is not None and handle.accepted:
                    cf=handle.cancel_goal_async(); deadline=time.monotonic()+3
                    while not cf.done() and time.monotonic()<deadline: rclpy.spin_once(node,timeout_sec=.05)
                    result['cancel_response_received']=bool(cf.done())
                    if cf.done(): result['cancel_accepted']=bool(cf.result().goals_canceling)
            except Exception as ce: log('Cancellation error: '+str(ce))
            log('Goal state may be uncertain. Stop Workshop, then stop/reset Lab before another goal.')
    finally:
        if node is not None: node.destroy_node()
        if rclpy.ok(): rclpy.shutdown()
        signal.signal(signal.SIGINT,old_int); signal.signal(signal.SIGTERM,old_term)
    return grid,plan,rows,result


def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--output',required=True,type=Path); args=parser.parse_args()
    out=args.output; out.mkdir(parents=True,exist_ok=True)
    with (out/'navigation_result.log').open('x',encoding='utf-8') as f:
        def log(msg): print(msg,flush=True); print(msg,file=f,flush=True)
        try: grid,plan,rows,result=run_navigation(out,log)
        except Exception as e:
            log('ERROR: '+str(e)); grid,plan,rows,result=None,[],[],{'utc':datetime.now(timezone.utc).isoformat(),'action_status':'UNKNOWN','demo_pass':False,'detail':str(e)}
        metrics=write_dashboard(out,grid,plan,rows,result)
        log('NAVIGATION PLOT: '+('PASS' if result['demo_pass'] else 'FAIL'))
        log('Dashboard: '+str(out/'navigation_dashboard.html'))
        log('This is one demonstration, not the full regression.')
        return 0 if metrics['demo_pass'] else 1


if __name__=='__main__':
    raise SystemExit(main())
