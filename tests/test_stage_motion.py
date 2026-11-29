import unittest

from tuhoc.ui.stage import Motion, ease_in_cubic, ease_in_out_cubic, interpolate, offstage_pos


class Root:
    def __init__(self):
        self.callbacks = {}
        self.count = 0

    def after(self, delay, callback):
        self.count += 1
        self.callbacks[self.count] = callback
        return self.count

    def after_cancel(self, job):
        self.callbacks.pop(job, None)


class StageMotionTests(unittest.TestCase):
    def test_geometry_and_easing(self):
        self.assertEqual(offstage_pos((10, 20, 30, 40), (200, 100), 'left'), (-30, 20))
        self.assertEqual(offstage_pos((10, 20, 30, 40), (200, 100), 'right'), (200, 20))
        self.assertEqual(offstage_pos((10, 20, 30, 40), (200, 100), 'top'), (10, -40))
        self.assertEqual(offstage_pos((10, 20, 30, 40), (200, 100), 'bottom'), (10, 100))
        self.assertEqual(interpolate((0, 2), (10, 6), .5), (5, 4))
        self.assertEqual(ease_in_cubic(1), 1)
        self.assertEqual(ease_in_out_cubic(.5), .5)

    def test_cancel_and_reduced_motion(self):
        root = Root()
        motion = Motion(root, clock=lambda: 0)
        values = []
        old = motion.token
        motion.tween((0,), (1,), 100, values.append)
        motion.cancel()
        motion.tween((0,), (1,), 100, values.append, token=old)
        self.assertFalse(root.callbacks)
        self.assertFalse(values)
        motion.reduced = True
        motion.tween((0,), (1,), 100, values.append)
        self.assertEqual(values, [(1,)])


if __name__ == '__main__':
    unittest.main()
