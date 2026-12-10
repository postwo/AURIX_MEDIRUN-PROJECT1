#!/usr/bin/env python3
"""README 시퀀스 다이어그램을 다시 만든다:  python3 docs/diagrams/sequences.py  (google-chrome 필요)"""
from pathlib import Path

from seqkit import div, me, msg, note, sequence

OUT = Path(__file__).resolve().parent.parent / 'images' / 'sequence'

WITNESS = ('목격자', '현장', 'purple', 'user')
BUTTON = ('ESP32 콜버튼', 'BTN_01', 'orange', 'txt:SOS')
MQTT = ('MQTT 브로커', 'mosquitto · mqtt_bridge', 'green', 'router')
DISPATCH = ('출동 검사', 'emergency_dispatcher', 'green', 'server')
QT = ('Qt 관제 대시보드', 'MissionController', 'gray', 'screen')
DB = ('DB', 'PostgreSQL', 'gray', 'db')
NAV = ('Nav2', 'Pi', 'blue', 'route')
ROBOT = ('로봇 (Pi)', '스피커 · arrival_return_manager', 'blue', 'bot')

sequence(OUT / 'scenario1_sos_dispatch.png', 'Scenario 1. SOS 호출과 AED 배송',
         'ESP32 콜버튼 → MQTT → 출동 검사 → Qt 대시보드 → Nav2 주행 → 도착',
         [WITNESS, BUTTON, MQTT, DISPATCH, QT, DB, NAV, ROBOT], [
             msg(0, 1, 'SOS 버튼 누름'),
             msg(1, 2, 'publish medirun/button "BTN_01"'),
             msg(2, 3, '/medirun/sensor/sos_button'),
             me(3, '쿨다운 · AED 적재 · 배터리 · 시스템 준비 확인'),
             msg(3, 4, '/medirun/mission/dispatch_request'),
             me(4, '대기열 등록 · 웨이포인트 파일(YAML)에서 BTN_01 좌표 조회'),
             msg(4, 5, 'mission INSERT'),
             msg(5, 4, 'mission id 반환', True),
             msg(4, 5, '이벤트 · 주행 세션 기록'),
             msg(4, 6, 'NavigateToPose(호출 구역)', hot=True),
             msg(4, 7, '음성 "응급 호출을 접수했습니다. 출동합니다"'),
             msg(6, 4, 'goal accepted → Navigating', True),
             note(6, 7, '주행 중 초음파 안전정지 — 10cm 안 장애물이면 정지'),
             msg(6, 4, 'result SUCCEEDED → Arrived', True),
             msg(4, 5, '도착 이벤트 기록'),
             msg(4, 7, '음성 "AED가 도착했습니다"'),
             msg(4, 7, 'arrival_notice {armed: true, home_pose}', hot=True),
             msg(7, 4, 'pi_return_status: armed', True),
             note(2, 4, '출동 불가 시 dispatch_rejection만 발행 (COOLDOWN · PAYLOAD_MISSING · LOW_BATTERY · SYSTEM_NOT_READY) — Qt로 출동 요청이 가지 않음'),
         ], 250)

sequence(OUT / 'scenario2_return_dock.png', 'Scenario 2. AED 반출과 자동 복귀',
         '도착 통지 이후 반출 감지 · 복귀 주행은 Pi가 로컬에서 처리 (Wi-Fi가 끊겨도 진행)',
         [('사용자', '현장', 'purple', 'user'), ('Arduino', '홀센서 A1', 'orange', 'magnet'),
          ('arduino_bridge', 'Pi · 시리얼', 'blue', 'chip'), ('복귀 관리', 'arrival_return_manager', 'blue', 'bot'),
          ('Nav2', 'Pi', 'blue', 'route'), ('정밀 도킹', 'docking_manager · ArUco', 'blue', 'parking'),
          QT, DB], [
             msg(0, 1, '수납함에서 AED 꺼냄'),
             msg(1, 2, '자석 이탈 (시리얼)'),
             msg(2, 3, '/arduino/payload_loaded = false'),
             me(3, '0.5초 유지 → 반출 확정'),
             msg(3, 6, 'pi_return_status: payload_removed', True),
             msg(6, 7, '반출 이벤트 기록'),
             note(2, 4, '반출 15초 후 복귀 · 미반출이면 1분마다 "AED를 반출해 주세요", 3분 후 복귀'),
             me(3, '음성 "홈으로 복귀합니다"'),
             msg(3, 4, 'NavigateToPose(HOME)', hot=True),
             msg(3, 6, 'pi_return_status: returning → ReturningHome', True),
             msg(6, 7, '복귀 주행 세션 기록'),
             msg(4, 3, 'result SUCCEEDED', True),
             me(3, '음성 "복귀했습니다"'),
             msg(3, 5, '/medirun/vision/dock_request = true'),
             me(5, 'ArUco 마커 탐색(최대 20초) · 정렬 · 접근'),
             msg(5, 6, '/medirun/vision/dock_result', hot=True),
             msg(6, 7, 'mission 상태 UPDATE (COMPLETED) · 이벤트 기록'),
             me(6, 'Completed · 음성 "도킹 완료했습니다"'),
         ], 230)

sequence(OUT / 'scenario3_exceptions.png', 'Scenario 3. 주행 중 예외 상황',
         '출동 검사(emergency_dispatcher)와 Qt 대시보드 MissionController의 예외 처리 흐름',
         [DISPATCH, QT, DB, NAV, ('로봇 (Pi)', 'arrival_return_manager · 도킹', 'blue', 'bot'),
          ('관제사', '대시보드 버튼', 'purple', 'operator')], [
             div('출동 거부'),
             me(0, '2초 쿨다운 · AED 미적재 · 배터리 30% 미만 · 시스템 미준비 → 거부'),
             note(0, 1, 'dispatch_rejection만 발행 — Qt로 출동 요청이 가지 않음'),
             div('주행 중 새 호출'),
             msg(0, 1, 'dispatch_request (BTN_02)'),
             me(1, '대기열에 추가 (같은 버튼이 이미 대기 중이면 무시)'),
             msg(1, 2, 'mission INSERT'),
             msg(2, 1, 'mission id 반환', True),
             me(1, '현재 미션 완료 30초 뒤 다음 호출 출동'),
             div('목표 실패'),
             msg(3, 1, 'goal rejected / result ABORTED', True),
             msg(1, 2, 'mission 상태 UPDATE (FAILED) · 이벤트 기록'),
             div('관제사 조작'),
             msg(5, 1, '미션 취소'),
             msg(1, 3, '목표 취소 (cancelGoal)'),
             msg(3, 1, 'result CANCELED', True),
             msg(1, 2, 'mission 상태 UPDATE (CANCELLED) · 사용자 조작 기록'),
             msg(5, 1, '홈 복귀'),
             msg(1, 4, 'arrival_notice {armed: false} (Pi 자동 복귀 해제)'),
             msg(1, 3, 'NavigateToPose(HOME)', hot=True),
             msg(3, 1, 'result SUCCEEDED', True),
             msg(1, 4, 'dock_request = true → 정밀 도킹'),
         ], 250)

sequence(OUT / 'scenario4_unremoved_offline.png', 'Scenario 4. 미반출과 Wi-Fi 단절',
         '도착 이후 단계는 Pi가 단독 처리 · PC가 못 받은 이벤트는 Pi에 저장했다가 재연결 시 재전송',
         [('복귀 관리', 'arrival_return_manager', 'blue', 'bot'), ('스피커', 'robot_audio_output', 'orange', 'speaker'),
          NAV, ('정밀 도킹', 'docking_manager · ArUco', 'blue', 'parking'),
          ('로컬 버퍼', 'pending_mission_events.jsonl', 'gray', 'file'), QT, DB], [
             div('AED 미반출'),
             me(0, '도착 후 홀센서 적재 상태 유지'),
             msg(0, 1, '1분마다 "AED를 반출해 주세요"'),
             me(0, '3분 경과 → AED를 실은 채 복귀 결정'),
             msg(0, 1, '"홈으로 복귀합니다"'),
             msg(0, 2, 'NavigateToPose(HOME)', hot=True),
             msg(2, 0, 'result SUCCEEDED', True),
             msg(0, 3, 'dock_request = true'),
             div('Wi-Fi 단절'),
             me(0, 'pi_return_status 구독자 0 → PC 끊김으로 판단, 복귀 · 도킹은 계속'),
             msg(0, 4, '보내지 못한 이벤트를 JSONL로 저장'),
             div('재연결'),
             me(0, '구독자 0 → 1 이상 변화 감지'),
             msg(4, 0, '저장된 이벤트 읽기', True),
             msg(0, 5, 'pi_return_status 재전송 (replayed: true)', hot=True),
             msg(5, 6, 'mission_id 기준으로 상태 · 이벤트 기록'),
         ], 230)
