"""拡張制御の元値復元・全Query・エラー停止を実機なしで検証する。"""
from contextlib import redirect_stdout
import datetime as dt
import io
import unittest

import run_integration_expanded_20261128 as expanded
from test_run_integration_endurance_20261128 import MockLink, envelope


class Device(MockLink):
    def __init__(self, fail=None):
        super().__init__(fail=fail)
        self.info = {name:'1' for name in expanded.base.INFO}
        self.info.update(AC_LINK='0',PS_ON_BACKUP='1',AUTO_CHARGE='2')
        self.charge_off = '0'
        self.backup_ready = '1'
        self.restart_ready = '0'

    def exchange(self, command, event):
        if command == self.fail:
            return super().exchange(command,event)
        if command == 'SD_USAGE?':
            value = '104923136/15910043648/0.659%'
        elif command == 'HOST_INFO? METER':
            value = 'OK:HOST_INFO:73AD3A60D10514E9:meter-host-relay-20261125.2:0123456789ABCDEF:READY'
        elif command.startswith('PARAM_'):
            item, value = command[6:].rsplit('_',1)
            self.info[item] = value
            value = 'OK'
        elif command[:-1] in self.info and command.endswith('?'):
            value = self.info[command[:-1]]
        elif command in ('CHARGE_OFF','CHARGE_OFF_CLEAR'):
            self.charge_off = '1' if command=='CHARGE_OFF' else '0'
            value = 'OK'
        elif command == 'CHARGE_OFF_STATUS?':
            value = self.charge_off
        elif command in ('BACKUP_OFF','BACKUP_ENABLE'):
            self.backup_ready = '1' if command=='BACKUP_ENABLE' else '0'
            value = 'OK'
        elif command == 'BACKUP_READY?':
            value = self.backup_ready
        elif command == 'OUTPUT_RESTART':
            self.restart_ready = '1'
            value = 'OK'
        elif command == 'RESTART_READY?':
            value = self.restart_ready
        elif command in ('RTC_DATE?','RTC_TIME?'):
            value = '20261128' if command=='RTC_DATE?' else '120000'
        elif command.startswith(('EL_','OL_')) and command.endswith('?'):
            value = '00000000' if command.endswith('_DATEHOUR?') else '255'
        elif command.startswith(('EL_REFRESH_','OL_REFRESH_')):
            value = 'OK'
        else:
            return super().exchange(command,event)
        self.commands.append(command)
        return value


class ExpandedTest(unittest.TestCase):
    def simulate(self, link=None, count=1):
        link = link or Device()
        waits = []
        output = io.StringIO()
        runner = expanded.ExpandedRunner(link,output,'CLEAR_ALL',count=count,
             sleep=waits.append,now=lambda:dt.datetime(2026,11,28,12,tzinfo=expanded.base.JST))
        with redirect_stdout(io.StringIO()):
            result = runner.run()
        return result, link.commands, waits, link

    def test_expanded_ten_sets_restore_and_all_history_queries(self):
        result, commands, waits, link = self.simulate(count=10)
        self.assertEqual(result['status'],'SEQUENCE_COMPLETE',result)
        self.assertEqual(result['completed_sets'],10)
        self.assertEqual(waits.count(60),9)
        self.assertEqual(link.info['PS_ON_BACKUP'],'1')
        self.assertEqual(link.info['AUTO_CHARGE'],'2')
        self.assertEqual(link.erp,('0','1'))
        self.assertEqual(link.charge_off,'0')
        self.assertEqual(link.backup_ready,'1')
        for field in ('parameter_restore_complete','charge_restore_complete','backup_restore_complete','erp_restored'):
            self.assertTrue(result[field])
        self.assertEqual(commands.count('EL_32_ID?'),20)
        self.assertEqual(commands.count('OL_64_DATEHOUR?'),20)
        self.assertEqual(commands.count('OUTPUT_RESTART'),10)
        self.assertEqual(commands.count('CLEAR_POWER'),10)
        self.assertEqual(commands.count('CLEAR_BATT'),10)
        self.assertEqual(commands.count('CLEAR_ALL'),10)
        self.assertGreater(commands.count('VOUT12?'),200)
        self.assertFalse(any(not c.endswith('?') and c.startswith(('CHARGE_ON','BATT_CHECK','QR_','AD_','AR_','CAL_','LIFE_SET','FW_UPDATE','D4','PARAM_RESET')) for c in commands))

    def test_cf_error_stops_before_backup_and_clear(self):
        result, commands, _, _ = self.simulate(Device(fail='CHARGE_OFF'))
        self.assertEqual(result['status'],'STOPPED')
        self.assertFalse(result['charge_restore_complete'])
        self.assertEqual(commands[-2:],['CHARGE_OFF','TEST_END'])
        self.assertNotIn('BACKUP_ENABLE',commands)
        self.assertNotIn('CLEAR_ALL',commands)

    def test_sp_error_records_unrestored_state(self):
        result, commands, _, _ = self.simulate(Device(fail='PARAM_PS_ON_BACKUP_0'))
        self.assertEqual(result['status'],'STOPPED')
        self.assertFalse(result['parameter_restore_complete'])
        self.assertFalse(result['backup_restore_complete'])
        self.assertNotIn('BACKUP_OFF',commands)

    def test_unsupported_existing_parameter_is_skipped_unchanged(self):
        link = Device()
        link.info['MAX_BACKUP_TIME'] = '15'
        result, commands, _, _ = self.simulate(link)
        self.assertEqual(result['status'],'SEQUENCE_COMPLETE',result)
        self.assertFalse(any(c.startswith('PARAM_MAX_BACKUP_TIME_') for c in commands))
        self.assertTrue(any(r['command']=='PARAM_MAX_BACKUP_TIME' for r in result['skipped']))

    def test_enabled_ac_link_skips_or(self):
        link = Device()
        link.info['AC_LINK'] = '1'
        result, commands, _, _ = self.simulate(link)
        self.assertEqual(result['status'],'SEQUENCE_COMPLETE',result)
        self.assertNotIn('OUTPUT_RESTART',commands)

    def test_non_target_info_change_stops(self):
        link = Device()
        original = link.exchange
        def exchange(command,event):
            result = original(command,event)
            if command=='PARAM_PS_ON_BACKUP_1':
                link.info['UNIT_SERIAL']='CHANGED'
            return result
        link.exchange = exchange
        result, commands, _, _ = self.simulate(link)
        self.assertEqual(result['status'],'STOPPED')
        self.assertIn('non-target mismatch',result['error'])
        self.assertNotIn('CLEAR_ALL',commands)

    def test_invalid_sd_usage_stops_before_product_controls(self):
        link = Device()
        original = link.exchange
        def exchange(command,event):
            if command=='SD_USAGE?':
                link.commands.append(command)
                return '100/0/0.000%'
            return original(command,event)
        link.exchange = exchange
        result, commands, _, _ = self.simulate(link)
        self.assertEqual(result['status'],'STOPPED')
        self.assertNotIn('CLEAR_ALL',commands)
        self.assertNotIn('CHARGE_OFF',commands)


if __name__ == '__main__':
    unittest.main()
