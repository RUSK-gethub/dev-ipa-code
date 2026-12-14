"""Generated TBD stubs and minimal headers for SDK-free iOS builds.

Using LLVM for Windows, dev-ipa-code can compile and link a small Objective-C
application without an iPhoneOS SDK.  The generated TBD files describe only the
Apple symbols the bundled headers declare.  A generated Mach-O executable links
against those declarations; it does not contain Apple's implementations.

This is intentionally a small, auditable surface.  It is not a replacement for
the iPhoneOS SDK, and it does not sign, provision, or install the result.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

TARGET = "arm64-ios"
PLATFORM = "ios"

_FOUNDATION_HEADER = """\
/*
 * Minimal Foundation declarations for the dev-ipa-code SDK-free build path.
 *
 * Ownership rules under -fno-objc-arc (manual reference counting):
 *   - alloc / new / copy / mutableCopy return an object the caller owns (+1).
 *   - init returns the receiver; ownership follows alloc.
 *   - convenience constructors such as +stringWithUTF8String: return a
 *     non-owned (+0) object.
 *   - release balances a +1 object; autorelease defers release.
 * Never write ARC-only code (strong/weak properties, ARC retain semantics,
 * __bridge casts) in projects built by this mode.
 */

#ifndef DSAP_MINIMAL_FOUNDATION_H
#define DSAP_MINIMAL_FOUNDATION_H

typedef signed char BOOL;
#define YES ((BOOL)1)
#define NO ((BOOL)0)
typedef long NSInteger;
typedef unsigned long NSUInteger;

@class NSString;

@protocol NSObject
- (BOOL)isEqual:(id)object;
- (NSUInteger)hash;
- (NSString *)description;
@end

__attribute__((objc_root_class))
@interface NSObject <NSObject>
+ (instancetype)alloc;
+ (instancetype)new;
+ (Class)class;
- (instancetype)init;
- (void)release;
- (id)retain;
- (id)autorelease;
- (BOOL)isKindOfClass:(Class)aClass;
@end

@interface NSString : NSObject
+ (instancetype)stringWithUTF8String:(const char *)utf8String;
- (NSUInteger)length;
- (const char *)UTF8String;
@end

@interface NSDictionary : NSObject
+ (instancetype)dictionary;
- (id)objectForKey:(id)key;
@end

@interface NSTimer : NSObject
+ (NSTimer *)scheduledTimerWithTimeInterval:(double)interval
                                     target:(id)target
                                   selector:(SEL)selector
                                   userInfo:(id)userInfo
                                    repeats:(BOOL)repeats;
- (void)invalidate;
@end

NSString *NSStringFromClass(Class aClass);

#endif
"""

_UIKIT_HEADER = """\
/*
 * Minimal UIKit declarations for the dev-ipa-code SDK-free build path.
 *
 * These are hand-written declarations.  Their selectors and class names match
 * the generated TBD stubs in dsap/sdk/stub.py.  The classes have no Apple
 * implementation on Windows; a device supplies UIKit at runtime.
 *
 * Ownership rules under -fno-objc-arc:
 *   - alloc/init, new, and copy return an owned (+1) object.
 *   - convenience constructors and class properties return non-owned (+0)
 *     objects.  Retain them explicitly if they must outlive the expression.
 *   - release every object you own, directly or through a `retain` property.
 * Do not write ARC-only code in this mode.
 */

#ifndef DSAP_MINIMAL_UIKIT_H
#define DSAP_MINIMAL_UIKIT_H

#import <Foundation/Foundation.h>

typedef double CGFloat;
typedef struct CGPoint { CGFloat x; CGFloat y; } CGPoint;
typedef struct CGSize { CGFloat width; CGFloat height; } CGSize;
typedef struct CGRect { CGPoint origin; CGSize size; } CGRect;

#ifndef nil
#define nil ((id)0)
#endif
#ifndef Nil
#define Nil ((Class)0)
#endif

static inline CGPoint CGPointMake(CGFloat x, CGFloat y) {
    CGPoint point = { x, y };
    return point;
}

static inline CGSize CGSizeMake(CGFloat width, CGFloat height) {
    CGSize size = { width, height };
    return size;
}

static inline CGRect CGRectMake(CGFloat x, CGFloat y, CGFloat width, CGFloat height) {
    CGRect rect = { { x, y }, { width, height } };
    return rect;
}

extern const CGRect CGRectZero;

typedef NSInteger NSIntegerAlias;
typedef NSUInteger UIControlEvents;
typedef NSUInteger UIControlState;
typedef NSUInteger UIButtonType;
typedef NSInteger NSLineBreakMode;
typedef NSInteger NSTextAlignment;

enum {
    UIControlEventTouchUpInside = 1 << 6,
    UIControlStateNormal = 0,
    UIControlStateHighlighted = 1 << 0,
    UIButtonTypeCustom = 0,
    UIButtonTypeSystem = 1,
    NSTextAlignmentLeft = 0,
    NSTextAlignmentCenter = 1,
    NSTextAlignmentRight = 2,
    NSLineBreakByTruncatingTail = 4
};

@class NSString;
@class UIView;
@class UIWindow;
@class UIViewController;
@class UILabel;
@class UIButton;
@class UISwitch;
@class UISlider;
@class UIFont;
@class UIColor;
@class UIScreen;

@protocol UIApplicationDelegate <NSObject>
@optional
- (BOOL)application:(id)application didFinishLaunchingWithOptions:(NSDictionary *)launchOptions;
@end

@interface UIResponder : NSObject
@end

@interface UIApplication : UIResponder
@end

@interface UIColor : NSObject
+ (UIColor *)whiteColor;
+ (UIColor *)blackColor;
+ (UIColor *)redColor;
+ (UIColor *)greenColor;
+ (UIColor *)blueColor;
+ (UIColor *)lightGrayColor;
+ (UIColor *)darkGrayColor;
+ (UIColor *)clearColor;
+ (UIColor *)colorWithRed:(CGFloat)red green:(CGFloat)green blue:(CGFloat)blue alpha:(CGFloat)alpha;
@end

@interface UIFont : NSObject
+ (UIFont *)systemFontOfSize:(CGFloat)size;
+ (UIFont *)boldSystemFontOfSize:(CGFloat)size;
@end

@interface UIScreen : NSObject
+ (UIScreen *)mainScreen;
@property (nonatomic, readonly) CGRect bounds;
@end

@interface UIView : UIResponder
- (instancetype)initWithFrame:(CGRect)frame;
@property (nonatomic) CGRect frame;
@property (nonatomic) CGRect bounds;
@property (nonatomic, retain) UIColor *backgroundColor;
- (void)addSubview:(UIView *)view;
- (void)removeFromSuperview;
@end

@interface UIWindow : UIView
- (instancetype)initWithFrame:(CGRect)frame;
@property (nonatomic, retain) UIViewController *rootViewController;
- (void)makeKeyAndVisible;
@end

@interface UIViewController : UIResponder
- (instancetype)init;
- (instancetype)initWithNibName:(NSString *)name bundle:(id)bundle;
@property (nonatomic, retain) UIView *view;
@end

@interface UILabel : UIView
@property (nonatomic, copy) NSString *text;
@property (nonatomic, retain) UIFont *font;
@property (nonatomic, retain) UIColor *textColor;
@property (nonatomic) NSTextAlignment textAlignment;
@property (nonatomic) NSInteger numberOfLines;
@property (nonatomic) NSLineBreakMode lineBreakMode;
@end

@interface UIButton : UIView
+ (instancetype)buttonWithType:(UIButtonType)buttonType;
- (void)addTarget:(id)target action:(SEL)action forControlEvents:(UIControlEvents)events;
- (void)setTitle:(NSString *)title forState:(UIControlState)state;
- (NSString *)titleForState:(UIControlState)state;
@property (nonatomic, readonly) UILabel *titleLabel;
@end

@interface UISwitch : UIView
@property (nonatomic, getter=isOn) BOOL on;
- (void)setOn:(BOOL)on animated:(BOOL)animated;
- (void)addTarget:(id)target action:(SEL)action forControlEvents:(UIControlEvents)events;
@end

@interface UISlider : UIView
@property (nonatomic) float minimumValue;
@property (nonatomic) float maximumValue;
@property (nonatomic) float value;
- (void)addTarget:(id)target action:(SEL)action forControlEvents:(UIControlEvents)events;
@end

int UIApplicationMain(int argc, char *argv[], id principalClassName, NSString *delegateClassName);

#endif
"""

_SAMPLE_MAIN = """\
/*
 * SDK-free iOS sample generated by `dsap init`.
 *
 * Build with: dsap build
 * The executable is linked against dev-ipa-code's TBD stubs. The resulting IPA
 * is unsigned; signing and device installation are separate steps.
 *
 * This sample uses manual reference counting (-fno-objc-arc).
 * alloc/init returns an object the caller owns (+1). Class properties such as
 * UIScreen.mainScreen and UIColor.whiteColor return non-owned (+0) objects.
 */

#import <UIKit/UIKit.h>
#import <Foundation/Foundation.h>

@interface AppDelegate : UIResponder <UIApplicationDelegate>
@property (nonatomic, retain) UIWindow *window;
@property (nonatomic, retain) UILabel *label;
@property (nonatomic, retain) UIButton *button;
@property (nonatomic, retain) UISwitch *toggle;
@property (nonatomic, retain) UISlider *slider;
@end

@implementation AppDelegate

- (BOOL)application:(UIApplication *)application
    didFinishLaunchingWithOptions:(NSDictionary *)launchOptions {
    (void)application;
    (void)launchOptions;

    CGRect bounds = [[UIScreen mainScreen] bounds];
    self.window = [[UIWindow alloc] initWithFrame:bounds];

    UIViewController *controller = [[UIViewController alloc] init];
    UIView *root = [[UIView alloc] initWithFrame:bounds];
    root.backgroundColor = [UIColor whiteColor];
    controller.view = root;

    UILabel *label = [[UILabel alloc] initWithFrame:CGRectMake(24.0, 120.0,
                                                               bounds.size.width - 48.0, 44.0)];
    label.text = @"Hello from Windows!";
    label.textColor = [UIColor blackColor];
    label.font = [UIFont boldSystemFontOfSize:24.0];
    label.textAlignment = NSTextAlignmentCenter;
    [root addSubview:label];
    self.label = label;

    UIButton *button = [UIButton buttonWithType:UIButtonTypeSystem];
    button.frame = CGRectMake(24.0, 190.0, bounds.size.width - 48.0, 44.0);
    [button setTitle:@"Tap me" forState:UIControlStateNormal];
    [root addSubview:button];
    self.button = button;

    UISwitch *toggle = [[UISwitch alloc] initWithFrame:CGRectMake(24.0, 250.0, 60.0, 32.0)];
    [root addSubview:toggle];
    self.toggle = toggle;

    UISlider *slider = [[UISlider alloc] initWithFrame:CGRectMake(24.0, 300.0,
                                                                  bounds.size.width - 48.0, 32.0)];
    slider.minimumValue = 0.0f;
    slider.maximumValue = 100.0f;
    slider.value = 50.0f;
    [root addSubview:slider];
    self.slider = slider;

    self.window.rootViewController = controller;
    [self.window makeKeyAndVisible];

    [root release];
    [controller release];
    return YES;
}

@end

int main(int argc, char *argv[]) {
    @autoreleasepool {
        return UIApplicationMain(argc, argv, nil, NSStringFromClass([AppDelegate class]));
    }
}
"""

_LAUNCH_SCREEN = """\
<?xml version="1.0" encoding="UTF-8"?>
<document type="com.apple.InterfaceBuilder3.CocoaTouch.Storyboard.XIB" version="3.0" toolsVersion="21701" targetRuntime="iOS.CocoaTouch" propertyAccessControl="none" useAutolayout="YES" launchScreen="YES" useTraitCollections="YES" useSafeAreas="YES" colorMatched="YES" initialViewController="launch-view-controller">
    <dependencies>
        <plugIn identifier="com.apple.InterfaceBuilder.IBCocoaTouchPlugin" version="21679"/>
        <capability name="Safe area layout guides" minToolsVersion="9.0"/>
        <capability name="documents saved in the Xcode 8 format" minToolsVersion="8.0"/>
    </dependencies>
    <scenes>
        <scene sceneID="launch-scene">
            <objects>
                <viewController id="launch-view-controller" sceneMemberID="viewController">
                    <view key="view" contentMode="scaleToFill" id="launch-view">
                        <rect key="frame" x="0.0" y="0.0" width="393" height="852"/>
                        <autoresizingMask key="autoresizingMask" widthSizable="YES" heightSizable="YES"/>
                        <color key="backgroundColor" systemColor="systemBackgroundColor"/>
                        <viewLayoutGuide key="safeArea" id="launch-safe-area"/>
                    </view>
                </viewController>
                <placeholder placeholderIdentifier="IBFirstResponder" id="launch-first-responder" userLabel="First Responder" sceneMemberID="firstResponder"/>
            </objects>
            <point key="canvasLocation" x="53" y="375"/>
        </scene>
    </scenes>
</document>
"""

_UIKIT_SYMBOLS = (
    "_UIApplicationMain",
    "_OBJC_CLASS_$_UIWindow",
    "_OBJC_CLASS_$_UIView",
    "_OBJC_CLASS_$_UIResponder",
    "_OBJC_CLASS_$_UIApplication",
    "_OBJC_CLASS_$_UILabel",
    "_OBJC_CLASS_$_UIColor",
    "_OBJC_CLASS_$_UIScreen",
    "_OBJC_CLASS_$_UIViewController",
    "_OBJC_CLASS_$_UIButton",
    "_OBJC_CLASS_$_UISwitch",
    "_OBJC_CLASS_$_UISlider",
    "_OBJC_CLASS_$_UIFont",
    "_OBJC_METACLASS_$_UIWindow",
    "_OBJC_METACLASS_$_UIView",
    "_OBJC_METACLASS_$_UIResponder",
    "_OBJC_METACLASS_$_UIApplication",
    "_OBJC_METACLASS_$_UILabel",
    "_OBJC_METACLASS_$_UIColor",
    "_OBJC_METACLASS_$_UIScreen",
    "_OBJC_METACLASS_$_UIViewController",
    "_OBJC_METACLASS_$_UIButton",
    "_OBJC_METACLASS_$_UISwitch",
    "_OBJC_METACLASS_$_UISlider",
    "_OBJC_METACLASS_$_UIFont",
)

_FOUNDATION_SYMBOLS = (
    "_NSStringFromClass",
    "_OBJC_CLASS_$_NSString",
    "_OBJC_CLASS_$_NSDictionary",
    "_OBJC_CLASS_$_NSTimer",
    "_OBJC_METACLASS_$_NSString",
    "_OBJC_METACLASS_$_NSDictionary",
    "_OBJC_METACLASS_$_NSTimer",
    "___CFConstantStringClassReference",
)

_LIBOBJC_SYMBOLS = (
    "_objc_msgSend",
    "_objc_msgSendSuper2",
    "_objc_alloc",
    "_objc_alloc_init",
    "_objc_autoreleasePoolPush",
    "_objc_autoreleasePoolPop",
    "_objc_release",
    "_objc_retain",
    "_objc_autorelease",
    "_objc_getProperty",
    "_objc_setProperty",
    "_objc_setProperty_nonatomic",
    "_objc_setProperty_atomic",
    "__objc_empty_cache",
    "_OBJC_CLASS_$_NSObject",
    "_OBJC_METACLASS_$_NSObject",
)

_LIBSYSTEM_SYMBOLS = (
    "_arc4random_uniform",
    "_memset",
    "_memcpy",
    "_memmove",
    "_bzero",
)


def _tbd(install_name: str, symbols: tuple[str, ...]) -> str:
    lines = "\n".join(f"      - {symbol}" for symbol in symbols)
    return (
        "--- !tapi-tbd\n"
        "tbd-version: 4\n"
        f"targets: [ {TARGET} ]\n"
        f"install-name: {install_name}\n"
        "current-version: 1.0\n"
        "compatibility-version: 1.0\n"
        "exports:\n"
        f"  - targets: [ {TARGET} ]\n"
        "    symbols:\n"
        f"{lines}\n"
        "...\n"
    )


@dataclass(frozen=True)
class StubToolchain:
    """Generated headers and TBD stubs used when no iPhoneOS SDK is present."""

    root: Path
    include_directory: Path
    libraries: tuple[Path, ...]
    ios_version: str

    @property
    def clang_arguments(self) -> tuple[str, ...]:
        return ("-I", str(self.include_directory))

    @property
    def tbd_paths(self) -> tuple[Path, ...]:
        return self.libraries

    def to_dict(self) -> dict[str, object]:
        return {
            "root": str(self.root),
            "include_directory": str(self.include_directory),
            "libraries": [str(path) for path in self.libraries],
            "ios_version": self.ios_version,
        }


_STUB_FILES: dict[Path, str] = {
    Path("include/Foundation/Foundation.h"): _FOUNDATION_HEADER,
    Path("include/UIKit/UIKit.h"): _UIKIT_HEADER,
    Path("sdk/UIKit.tbd"): _tbd(
        "/System/Library/Frameworks/UIKit.framework/UIKit", _UIKIT_SYMBOLS
    ),
    Path("sdk/Foundation.tbd"): _tbd(
        "/System/Library/Frameworks/Foundation.framework/Foundation", _FOUNDATION_SYMBOLS
    ),
    Path("sdk/libobjc.tbd"): _tbd("/usr/lib/libobjc.A.dylib", _LIBOBJC_SYMBOLS),
    Path("sdk/libSystem.tbd"): _tbd("/usr/lib/libSystem.B.dylib", _LIBSYSTEM_SYMBOLS),
}

_STUB_LIBRARIES = (
    "UIKit.tbd",
    "Foundation.tbd",
    "libobjc.tbd",
    "libSystem.tbd",
)


def write_stub_toolchain(root: Path, *, ios_version: str) -> StubToolchain:
    """Write missing or outdated stub files below *root* and return their paths."""

    for relative, content in _STUB_FILES.items():
        path = root / relative
        try:
            if path.is_file() and path.read_text(encoding="utf-8") == content:
                continue
        except (OSError, UnicodeDecodeError):
            pass
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")

    return StubToolchain(
        root=root,
        include_directory=root / "include",
        libraries=tuple(root / "sdk" / name for name in _STUB_LIBRARIES),
        ios_version=ios_version,
    )


def sample_main_source() -> str:
    """Return the Objective-C sample written by ``dsap init``."""

    return _SAMPLE_MAIN


def launch_screen_storyboard() -> str:
    """Return the LaunchScreen.storyboard bundled with generated app bundles."""

    return _LAUNCH_SCREEN


__all__ = [
    "PLATFORM",
    "TARGET",
    "StubToolchain",
    "launch_screen_storyboard",
    "sample_main_source",
    "write_stub_toolchain",
]
