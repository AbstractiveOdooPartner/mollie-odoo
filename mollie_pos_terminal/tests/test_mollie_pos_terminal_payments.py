import json
from unittest.mock import patch

import requests

from odoo.tests import TransactionCase, tagged

OPEN_RESPONSE = {'resource': 'payment', 'id': 'tr_test', 'status': 'open'}
NOT_FOUND_RESPONSE = {
    'status': 404,
    'title': 'Not Found',
    'detail': 'No payment exists with token tr_test.',
}


def _mollie_response(status_code, payload):
    response = requests.Response()
    response.status_code = status_code
    response._content = json.dumps(payload).encode()
    response.url = 'https://api.mollie.com/v2/payments/tr_test?embed=refunds'
    return response


@tagged('post_install', '-at_install')
class TestMolliePosTerminalPayments(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        terminal = cls.env['mollie.pos.terminal'].create({'name': 'Test terminal'})
        cls.payment = cls.env['mollie.pos.terminal.payments'].create({
            'name': 'tr_test',
            'mollie_uid': 'uid-test',
            'terminal_id': terminal.id,
            'mollie_latest_response': OPEN_RESPONSE,
            'status': 'open',
        })
        cls.refund = cls.env['mollie.pos.terminal.payments'].create({
            'name': 're_test',
            'terminal_id': terminal.id,
            'status': 'pending',
            'parent_payment_id': cls.payment.id,
        })

    def _get_status(self, status_code, payload):
        with patch('odoo.addons.mollie_pos_terminal.models.mollie_pos_terminal.requests.request',
                   return_value=_mollie_response(status_code, payload)):
            return self.env['mollie.pos.terminal.payments'].get_mollie_payment_status(transaction_id='tr_test')

    def test_unknown_payment_keeps_last_status(self):
        with self.assertLogs('odoo.addons.mollie_pos_terminal', level='WARNING'):
            result = self._get_status(404, NOT_FOUND_RESPONSE)
        self.assertEqual(self.payment.status, 'open')
        self.assertEqual(self.payment.mollie_latest_response, OPEN_RESPONSE)
        self.assertEqual(result, OPEN_RESPONSE)

    def test_paid_payment_is_stored(self):
        result = self._get_status(200, {'resource': 'payment', 'id': 'tr_test', 'status': 'paid'})
        self.assertEqual(self.payment.status, 'paid')
        self.assertEqual(result['status'], 'paid')

    def test_processing_refund_is_stored(self):
        self._get_status(200, {
            'resource': 'payment',
            'id': 'tr_test',
            'status': 'paid',
            '_embedded': {'refunds': [{'resource': 'refund', 'id': 're_test', 'status': 'processing'}]},
        })
        self.assertEqual(self.refund.status, 'processing')
