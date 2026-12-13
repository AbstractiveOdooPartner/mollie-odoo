from odoo.tests.common import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestJournalQueue(TransactionCase):
    def test_journal_count_respects_queue_access(self):
        reader = new_test_user(self.env, login="mollie_invoice", groups="account.group_account_invoice")
        accountant = new_test_user(self.env, login="mollie_account", groups="account.group_account_user")
        queue = self.env["mollie.transaction.queue"]
        self.assertFalse(queue.with_user(reader).has_access("read"))
        journal = self.env["account.journal"].create({"name": "Test queue", "code": "TQ15", "type": "general"})
        queue.create({"journal_id": journal.id})
        self.assertEqual(journal.with_user(accountant).mollie_queue_statement_count, 1)
        self.assertEqual(journal.with_user(reader).mollie_queue_statement_count, 0)
