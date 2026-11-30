# Hướng dẫn tích hợp theme Vũ trụ / Maya

Mọi thông số hoạt ảnh nằm trong `theme.json` (mục `motion`). Bản web mẫu: https://claude.ai/artifact/Vx3p8xM2tKbUUJ5zS1SPXZ

## Nút (hover có hoạt ảnh)
- Nền: `button_{state}_plain.png` (state = primary | secondary | hover | pressed | disabled).
- Chồng sprite: `deco_primary/secondary.png` (+ `deco_shadow.png`).
- Vũ trụ: ngôi sao nhấp nháy; hover thì xoay 90°, phóng lên 1.7x, quầng sáng hiện, nhấp nháy nhanh hơn (1.2s).
- Maya: kim tự tháp nhấp nhô; hover thì nâng lên 10px, bóng thu nhỏ, nhấp nhô nhanh hơn (1.2s); nhấn thì hạ 3px.
- Disabled: ẩn sprite.

## Flutter (rút gọn)
```dart
class ThemedButton extends StatefulWidget {
  const ThemedButton({super.key, required this.label, this.onTap, this.dark = true, this.secondary = false});
  final String label; final VoidCallback? onTap; final bool dark, secondary;
  @override State<ThemedButton> createState() => _ThemedButtonState();
}
class _ThemedButtonState extends State<ThemedButton> with SingleTickerProviderStateMixin {
  late final c = AnimationController(vsync: this, duration: const Duration(seconds: 3));
  bool hover = false, down = false;
  @override void initState() { super.initState(); c.repeat(reverse: true); }
  @override void dispose() { c.dispose(); super.dispose(); }
  @override Widget build(BuildContext context) {
    final t = widget.dark ? 'dark' : 'light', k = widget.secondary ? 'secondary' : 'primary';
    final off = widget.onTap == null;
    final st = off ? 'disabled' : down ? 'pressed' : hover ? 'hover' : k;
    final still = MediaQuery.of(context).disableAnimations;
    c.duration = Duration(milliseconds: hover ? 1200 : 3000);
    return MouseRegion(
      onEnter: (_) => setState(() => hover = true), onExit: (_) => setState(() => hover = false),
      child: GestureDetector(
        onTapDown: (_) => setState(() => down = true), onTapUp: (_) => setState(() => down = false),
        onTapCancel: () => setState(() => down = false), onTap: widget.onTap,
        child: AspectRatio(aspectRatio: 480 / 144, child: LayoutBuilder(builder: (_, b) {
          final s = b.maxWidth / 480;
          Widget at(double cx, double cy, double w, double h, Widget child) =>
              Positioned(left: (cx - w / 2) * s, top: (cy - h / 2) * s, width: w * s, height: h * s, child: child);
          return AnimatedBuilder(animation: c, builder: (_, __) {
            final v = still ? 0.5 : Curves.easeInOut.transform(c.value);
            return Stack(children: [
              Positioned.fill(child: Image.asset('assets/$t/button_${st}_plain.png', fit: BoxFit.fill)),
              if (!off && widget.dark) ...[
                at(432, 36, 60, 60, Opacity(opacity: hover ? 1 : .5 * v, child: Image.asset('assets/dark/deco_shadow.png'))),
                at(432, 36, 45, 45, AnimatedRotation(turns: hover ? .25 : 0, duration: const Duration(milliseconds: 350),
                  child: Transform.scale(scale: (hover ? 1.5 : .6) + (hover ? .3 : .65) * v,
                    child: Opacity(opacity: .12 + .88 * v, child: Image.asset('assets/dark/deco_$k.png'))))),
              ],
              if (!off && !widget.dark) ...[
                at(46, 104, 40, 8, AnimatedScale(scale: hover ? .65 : 1, duration: const Duration(milliseconds: 300),
                  child: Opacity(opacity: hover ? .5 : .35, child: Image.asset('assets/light/deco_shadow.png', fit: BoxFit.fill)))),
                at(48, 46, 40, 36, Transform.translate(
                  offset: Offset(0, s * (down ? 3 : hover ? -10 + 4 * v : -4 * v)),
                  child: Image.asset('assets/light/deco_$k.png'))),
              ],
              Center(child: Padding(padding: EdgeInsets.only(left: widget.dark ? 0 : 12 * s), child: Text(widget.label))),
            ]);
          });
        })),
      ),
    );
  }
}
```
Khai báo assets trong `pubspec.yaml`: `assets: [assets/dark/, assets/light/]`.

## Android Compose / iOS SwiftUI
Cùng logic: `infiniteTransition` / `withAnimation(.easeInOut.repeatForever())`, đổi thông số theo `motion.<theme>.button_deco.states.hover` khi `isHovered` hoặc `isPressed`.
