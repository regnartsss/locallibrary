import os
from datetime import datetime

import psycopg2
from django.conf import settings
from django.shortcuts import render
from django.views.static import serve


CPU_ROOT = os.path.join(settings.BASE_DIR, 'cpu_compare')


def cpu_compare(request, path=''):
    if not path or path.endswith('/'):
        path = path + 'index.html'
    return serve(request, path, document_root=CPU_ROOT)


HOST = os.environ.get('MONITOR_DB_HOST', 'localhost')
USER = os.environ.get('MONITOR_DB_USER', 'user_bot')
PASSWORD = os.environ.get('MONITOR_DB_PASSWORD', 'z15X3vdy%')
DB = os.environ.get('MONITOR_DB_NAME', 'db_vs_bot')
PORT = int(os.environ.get('MONITOR_DB_PORT', '5432'))


def bd_fetchall(query):
    conn = psycopg2.connect(
        database=DB, user=USER, password=PASSWORD, host=HOST, port=PORT
    )
    try:
        with conn.cursor() as cursor:
            cursor.execute(query)
            return cursor.fetchall()
    finally:
        conn.close()


def data_monitor():
    return datetime.today().strftime("%H:%M:%S %d/%m/%Y")


def index(request):
    by_region = {}
    req = """SELECT db_devices.kod, region_mon, name, sdwan, status_tu0, status_tu1, "link_Gi0/0/0", "link_Gi0/0/1", "link_tu1", "lte", region_text, "ssh_protocol_0/0/1", ssh_protocol_tu1, "ssh_status_0/0/1", "ssh_protocol_0/0/0", ssh_protocol_tu0, "ssh_status_0/0/0", db_devices.close  FROM db_devices LEFT JOIN db_status ON db_devices.kod = db_status.kod WHERE db_status.kod is not null and hostname is not null ORDER BY name"""
    rows = bd_fetchall(req)

    for row in rows:
        ssh_protocol_001 = row[11]
        ssh_protocol_tu1 = row[12]
        ssh_status_001 = row[13]
        ssh_protocol_000 = row[14]
        ssh_protocol_tu0 = row[15]
        ssh_status_000 = row[16]
        name = row[2][:15]
        close = row[17]
        st1, st2, sd = status(
            row[4], row[5], row[3], row[6], row[7], row[8], row[9],
            ssh_protocol_001, ssh_protocol_tu1, ssh_status_001,
            ssh_protocol_000, ssh_protocol_tu0, ssh_status_000, close,
        )
        temp = [sd, st1, st2, name]
        temp_reg = ['⚪️', '⚪️', '⚪️', row[10]]
        region_key = row[1]
        try:
            if len(by_region[region_key]) > 25:
                overflow_key = region_key + 0.5
                try:
                    by_region[overflow_key].append(temp)
                except KeyError:
                    by_region[overflow_key] = [temp]
            else:
                by_region[region_key].append(temp)
        except KeyError:
            by_region[region_key] = [temp_reg, temp]

    kod = sorted(by_region.items(), key=lambda k: k)

    # Как раньше: высота столбца от числа устройств, не регистраторов
    num = len(rows) // 6
    columns = {}
    col_idx = 0
    row_in_col = 0
    req = """SELECT db_devices.kod, name, down, disk, ip, cam, cam_down, script, db_devices.loopback0, db_registrator.close FROM db_devices
    LEFT JOIN db_registrator ON db_devices.kod = db_registrator.kod WHERE db_registrator.ip is not null ORDER BY name, db_registrator.hostname"""
    rows = bd_fetchall(req)

    for row in rows:
        close = row[9]
        if row[2] == 1:
            reg_st, disk_st, cam_st, script_st = "🟥", "🟥", "🟥", "🟥"
        else:
            reg_st = registrator(row[2])
            disk_st = disk(row[3])
            cam_st = cam(row[5], row[6])
            script_st = disk(row[7])
            if reg_st == "⬜️":
                cam_st = "⬜️"
        if close:
            disk_st = '⬛️'
            reg_st = '⬛️'
            cam_st = '⬛️'
            script_st = '⬛️'

        name_parts = (row[1] or "").split()
        if name_parts:
            n1 = name_parts[0]
            n2 = ' '.join(name_parts[1:])
            if len(n1) > 5:
                n1 = n1[:4]
            name = f"{n1} {n2}"[:13]
        else:
            name = ""

        # [name, reg, disk, ip, cam, script] — в шаблоне показываем disk + name
        temp = [name, reg_st, disk_st, row[4], cam_st, script_st]
        if col_idx not in columns:
            columns[col_idx] = []
        columns[col_idx].append(temp)

        if row_in_col == num:
            row_in_col = 0
            col_idx += 1
        else:
            row_in_col += 1

    reg = sorted(columns.items(), key=lambda k: k)
    return render(
        request,
        'index.html',
        context={'kod': kod, 'reg': reg, 'time': data_monitor()},
    )


def cam(all_cams, up):
    if all_cams == up:
        return "🟩"
    return "🟨"


def disk(row):
    if row == "OK":
        return "🟩"
    if row == "ERROR":
        return "🟦"
    return "⬜️"


def registrator(row):
    if row == 1:
        return "🟥"
    if row == 0:
        return "🟩"
    return "⬜️"


def status(
    s1, s2, sdwan, linkgi0, linkgi1, linktu1, lte,
    ssh_protocol_001, ssh_protocol_tu1, ssh_status_001,
    ssh_protocol_000, ssh_protocol_tu0, ssh_status_000, close,
):
    ch1, ch2, sd = '🟡', '🟡', "⚪"
    if s1 == 1:
        ch1 = "🟢"
    elif s1 == 0:
        ch1 = "🔴"
    if s2 == 1:
        ch2 = "🟢"
    elif s2 == 0:
        ch2 = "🔴"

    if linkgi0 == 2 and ssh_protocol_000 == 0 and ssh_protocol_tu0 == 0 and ssh_status_000 == 0:
        ch1 = "🔵"
    if ssh_protocol_000 == 0 and ssh_protocol_tu0 == 0 and ssh_status_000 == 1:
        ch1 = "✔️"

    if linkgi1 == 2 and ssh_protocol_001 == 0 and ssh_protocol_tu1 == 0 and ssh_status_001 == 0:
        ch2 = "🔵"
    if ssh_protocol_001 == 0 and ssh_protocol_tu1 == 0 and ssh_status_001 == 1:
        ch2 = "✔️"

    if linktu1 == 1 and linkgi1 == 2 and lte == 1:
        ch2 = "📶"

    if s1 == 0 and s2 == 0:
        ch1 = "🔴"
        ch2 = "🔴"

    if sdwan == 0:
        sd = "⚫"
    if close:
        ch1, ch2, sd = '⚫️', '⚫️', '⚫️'
    return ch1, ch2, sd
